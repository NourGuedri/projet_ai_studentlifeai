from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from mails.models import EmailMessage

from .models import Availability, CourseException, RecurringEvent, StudySession, Task


class EmailAndRevisionTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("m@x.tn", "Motdepasse123!")
        self.client.force_authenticate(self.user)
        self.day = timezone.localdate() + timedelta(1)
        for start, end in (("08:45", "10:15"), ("10:30", "12:00")):
            RecurringEvent.objects.create(owner=self.user, title="Base de données avancée", weekday=self.day.weekday(),
                                          start=start, end=end, valid_from=self.day - timedelta(30), valid_to=self.day + timedelta(30))

    def test_email_is_only_proposed_then_applied(self):
        EmailMessage.objects.create(owner=self.user, subject="Cours Bases de données avancée", body="...", is_important=True)
        make_up = str(self.day + timedelta(3))
        answer = {"changes": [{"kind": "annulation", "title": "base de données avancée", "date": str(self.day)},
                              {"kind": "rattrapage", "title": "base de données avancée", "date": make_up, "start": "09:00", "end": "12:00"}]}
        with patch("planning.emails.ai.generate_json", return_value=answer) as gemini:
            rows = self.client.post("/api/planning/email-changes/").data["changes"]
            self.client.post("/api/planning/email-changes/")
        self.assertEqual(gemini.call_count, 1)
        self.assertEqual((len(rows), CourseException.objects.count(), RecurringEvent.objects.count()), (2, 0, 2))
        for row in rows:
            self.assertEqual(self.client.post(f"/api/planning/email-changes/{row['id']}/", {"accept": True}, format="json").status_code, 200)
        self.assertEqual(CourseException.objects.count(), 2)
        self.assertEqual(RecurringEvent.objects.filter(valid_from=make_up, title="Base de données avancée").count(), 1)

    def test_revision_without_task_saved_only_on_validation(self):
        for weekday in range(7):
            Availability.objects.create(owner=self.user, weekday=weekday, start="14:00", end="20:00")
        items = self.client.post("/api/planning/generate/", {"start": str(self.day)}, format="json").data["items"]
        self.assertEqual([i["title"] for i in items], ["Révision : Base de données avancée"])
        self.assertEqual(items[0]["date"], str(self.day))
        self.assertEqual(Task.objects.count(), 0)
        self.assertEqual(self.client.post("/api/planning/apply/", {"items": items}, format="json").status_code, 200)
        self.assertEqual((Task.objects.count(), StudySession.objects.count()), (1, 1))
        self.assertEqual(self.client.post("/api/planning/generate/", {"start": str(self.day)}, format="json").data["items"], [])

    def test_holiday_cancels_weekly_courses_but_keeps_make_up(self):
        RecurringEvent.objects.create(owner=self.user, title="Rattrapage", weekday=self.day.weekday(), start="14:00", end="16:00",
                                      valid_from=self.day, valid_to=self.day)
        rows = self.client.post("/api/planning/email-changes/", {"holiday": str(self.day)}, format="json").data["changes"]
        row = next(r for r in rows if r["date"] == str(self.day))
        self.assertEqual(CourseException.objects.count(), 0)
        self.client.post(f"/api/planning/email-changes/{row['id']}/", {"accept": True}, format="json")
        week = self.client.get(f"/api/planning/week/?start={self.day}&days=1").data
        self.assertEqual([x["title"] for x in week], ["Rattrapage"])

    def test_new_year_is_proposed(self):
        from datetime import date

        RecurringEvent.objects.all().update(weekday=4, valid_from=date(2026, 9, 1), valid_to=date(2027, 6, 1))
        with patch("planning.scheduler.now", return_value=(date(2026, 12, 28), 600)):
            rows = self.client.post("/api/planning/email-changes/").data["changes"]
        self.assertEqual([(r["kind"], r["date"]) for r in rows], [("ferie", "2027-01-01")])
