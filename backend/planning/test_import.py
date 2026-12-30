from datetime import timedelta
from io import BytesIO

import pymupdf
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont
from rest_framework.test import APITestCase

from .models import RecurringEvent

URL = "/api/planning/import-timetable/"
EXPECTED = [("Algebra", 0, "08:00", "10:00"), ("Python", 1, "14:00", "16:00")]
CARDS = [(200, 90, "LUNDI"), (600, 90, "MARDI"), (200, 200, "Algebra"), (200, 240, "08:00 - 10:00"),
         (600, 400, "Python"), (600, 440, "14:00 - 16:00")]


def picture(fmt, dark=False):
    image = Image.new("RGB", (1000, 600), "black" if dark else "white")
    draw = ImageDraw.Draw(image)
    for x, y, text in CARDS:
        draw.text((x, y), text, fill="white" if dark else "black", font=ImageFont.load_default(size=30))
    out = BytesIO()
    image.save(out, fmt)
    return out.getvalue()


def keys(data):
    return [(c["title"], c["weekday"], c["start"], c["end"]) for c in data["courses"]]


class ImportTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("i@x.tn", "Motdepasse123!")
        self.client.force_authenticate(self.user)
        today = timezone.localdate()
        self.course = {"title": "Algebra", "weekday": 0, "start": "08:00", "end": "10:00", "room": "",
                       "valid_from": str(today - timedelta(30)), "valid_to": str(today + timedelta(60))}

    def send(self, name, data):
        return self.client.post(URL, {"file": SimpleUploadedFile(name, data)})

    def bulk(self, **extra):
        return self.client.post("/api/planning/courses-bulk/", {"courses": [self.course], **extra}, format="json")

    def test_png_jpg_and_scanned_pdf(self):
        doc = pymupdf.open()
        doc.new_page(width=1000, height=600).insert_image(pymupdf.Rect(0, 0, 1000, 600), stream=picture("PNG"))
        for name, data in (("a.png", picture("PNG", dark=True)), ("a.jpg", picture("JPEG")), ("s.pdf", doc.tobytes())):
            r = self.send(name, data)
            self.assertEqual((r.status_code, keys(r.data)), (200, EXPECTED), name)
        self.assertEqual(RecurringEvent.objects.count(), 0)

    def test_digital_pdf(self):
        doc = pymupdf.open()
        page = doc.new_page(width=1000, height=600)
        for x, y, text in CARDS:
            page.insert_text((x, y), text, fontsize=24)
        self.assertEqual(keys(self.send("d.pdf", doc.tobytes()).data), EXPECTED)

    def test_excel_grid_with_merged_cells_and_missing_data(self):
        book, out = Workbook(), BytesIO()
        for row in (["Heure", "Lundi", "Mardi"], ["08h-09h", "Algebra\nB12", None], ["09h-10h", None, "Python"]):
            book.active.append(row)
        book.active.merge_cells("B2:B3")
        book.save(out)
        r = self.send("g.xlsx", out.getvalue())
        self.assertEqual(keys(r.data), [("Algebra", 0, "08:00", "10:00"), ("Python", 1, "09:00", "10:00")])
        self.assertEqual(r.data["courses"][0]["room"], "B12")
        book, out = Workbook(), BytesIO()
        book.active.append(["Subject", "Day", "Start", "End"])
        book.active.append(["AI", "Monday", "12h", "10h"])
        book.save(out)
        row = self.send("l.xlsx", out.getvalue()).data["courses"][0]
        self.assertIn("Horaires incohérents.", row["warnings"])

    def test_bad_files(self):
        for name, data in (("a.png", b"pas une image"), ("a.exe", b"MZ"), ("a.pdf", b""), ("b.png", picture("PNG")[:40])):
            self.assertEqual(self.send(name, data).status_code, 400, name)

    def test_duplicates_conflicts_and_history(self):
        self.assertTrue(self.bulk().data["saved"])
        self.assertEqual(self.bulk().data["duplicates"], ["Algebra"])
        self.course["title"] = "Autre"
        self.assertFalse(self.bulk().data["saved"])
        self.assertEqual(RecurringEvent.objects.count(), 1)
        old = RecurringEvent.objects.get()
        self.client.patch(f"/api/planning/courses/{old.id}/", {"start": "09:00"})
        old.refresh_from_db()
        self.assertEqual((old.start.hour, old.valid_to < timezone.localdate()), (8, True))
        self.assertEqual(RecurringEvent.objects.count(), 2)

    def test_other_user_isolated(self):
        self.bulk()
        self.client.force_authenticate(get_user_model().objects.create_user("j@x.tn", "Motdepasse123!"))
        pk = RecurringEvent.objects.get().id
        self.assertEqual(self.client.delete(f"/api/planning/courses/{pk}/").status_code, 404)
