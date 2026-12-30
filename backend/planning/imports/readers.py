"""Contrôle des fichiers et lecture directe (Excel, PDF) ou par OCR (images, scans). Rien n'est écrit sur le serveur."""
import zipfile
from functools import lru_cache
from io import BytesIO

from . import grid

MAX_SIZE = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000


class ImportFileError(Exception):
    pass


def sniff(name, data):
    """Le contenu réel doit correspondre à l'extension."""
    kinds = {"pdf": b"%PDF-", "xlsx": b"PK\x03\x04", "png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8\xff"}
    ext = name.lower().rsplit(".", 1)[-1].replace("jpeg", "jpg")
    if ext not in kinds:
        raise ImportFileError("Formats acceptés : PDF, XLSX, JPG, JPEG et PNG.")
    if not data:
        raise ImportFileError("Le fichier est vide.")
    if not data.startswith(kinds[ext]):
        raise ImportFileError("Le contenu du fichier ne correspond pas à son extension.")
    return ext


@lru_cache(maxsize=1)
def engine():
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        raise ImportFileError("L'OCR n'est pas installé sur le serveur (pip install -r requirements.txt).")
    return RapidOCR()


def ocr(image):
    import numpy as np

    result, _ = engine()(np.array(image.convert("RGB")))
    return [{"text": text, "x0": min(p[0] for p in box), "x1": max(p[0] for p in box),
             "y0": min(p[1] for p in box), "y1": max(p[1] for p in box), "conf": float(score)}
            for box, text, score in result or []]


def read_image(image):
    """Orientation, contraste, thème sombre, agrandissement, puis OCR."""
    from PIL import Image, ImageFilter, ImageOps, ImageStat

    if image.width * image.height > MAX_PIXELS:
        raise ImportFileError("Image trop grande (40 mégapixels maximum).")
    image = ImageOps.exif_transpose(image).convert("L")
    if ImageStat.Stat(image).mean[0] < 110:
        image = ImageOps.invert(image)
    scale = min(3, max(1, 1900 / image.width))
    image = image.resize((int(image.width * scale), int(image.height * scale)), Image.LANCZOS)
    image = ImageOps.autocontrast(image, cutoff=1)
    warnings = []
    if ImageStat.Stat(image.filter(ImageFilter.FIND_EDGES)).var[0] < 100:
        warnings.append("Image peu nette : vérifiez chaque ligne.")
    best = []
    for angle in (0, 90, 270, 180):
        items = ocr(image.rotate(angle, expand=True))
        courses = grid.parse(items)
        if len(courses) > len(best):
            best = courses
        if best and sum(grid.day_of(i["text"]) is not None for i in items) >= 2:
            break
    return best, warnings


def read_pdf(data):
    import pymupdf
    from PIL import Image

    with pymupdf.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise ImportFileError("PDF protégé par mot de passe.")
        if doc.page_count > 5:
            raise ImportFileError("PDF limité à 5 pages.")
        courses, warnings = [], []
        for page in doc:
            items = [{"text": "".join(s["text"] for s in line["spans"]).strip(), "conf": None,
                      "x0": line["bbox"][0], "y0": line["bbox"][1], "x1": line["bbox"][2], "y1": line["bbox"][3]}
                     for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])]
            found = grid.parse([i for i in items if i["text"]])
            if not found:  # page scannée ou image intégrée
                zoom = min(200 / 72, (MAX_PIXELS / max(1, page.rect.width * page.rect.height)) ** 0.5)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
                found, extra = read_image(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
                warnings += extra
            courses += found
        return courses, warnings


HEADERS = {"matiere": "title", "subject": "title", "course": "title", "jour": "weekday", "day": "weekday",
           "debut": "start", "start": "start", "fin": "end", "end": "end", "salle": "room", "room": "room"}


def text_of(value):
    return value.strftime("%H:%M") if hasattr(value, "strftime") else str(value).strip()


def read_list(rows):
    for n, row in enumerate(rows[:10]):
        header = [HEADERS.get(grid.plain(str(c or ""))) for c in row]
        if {"title", "weekday", "start", "end"} <= set(header):
            break
    else:
        return []
    found = []
    for row in rows[n + 1:]:
        r = {k: text_of(v) for k, v in zip(header, row) if k and v is not None}
        if r.get("title"):
            clock = lambda v: (v.lower().replace("h", ":") + "00" if v.lower().endswith("h") else v.lower().replace("h", ":"))
            found.append({"title": r["title"], "weekday": grid.day_of(r.get("weekday", "")), "start": clock(r.get("start", "")),
                          "end": clock(r.get("end", "")), "room": r.get("room", ""), "confidence": None,
                          "association": "colonnes du tableau", "warnings": []})
    return found


def read_excel(data):
    from openpyxl import load_workbook

    with zipfile.ZipFile(BytesIO(data)) as archive:
        if sum(i.file_size for i in archive.infolist()) > 30 * 1024 * 1024:
            raise ImportFileError("Classeur trop volumineux.")
    courses = []
    for sheet in load_workbook(BytesIO(data), data_only=True):
        if sheet.max_row > 500 or sheet.max_column > 60:
            raise ImportFileError("Feuille trop grande (500 lignes et 60 colonnes maximum).")
        rows = list(sheet.iter_rows(values_only=True))
        found = read_list(rows)
        if not found:
            spans = {(m.min_row, m.min_col): (m.max_row, m.max_col) for m in sheet.merged_cells.ranges}
            items = []
            for row in sheet.iter_rows():
                for c in row:
                    if c.value is None:
                        continue
                    r2, c2 = spans.get((c.row, c.column), (c.row, c.column))
                    for n, line in enumerate(text_of(c.value).split("\n")):
                        # les lignes d'une cellule gardent la même position et leur ordre
                        items.append({"text": line, "conf": None, "x0": c.column, "x1": c2 + 1, "y0": c.row, "y1": r2 + 1,
                                      "order": (c.row, c.column, n)})
            found = grid.parse(merge_lines(items), cluster=False)
        courses += found
    return courses, []


def merge_lines(items):
    """Réunit les lignes d'une même cellule en un seul bloc."""
    cells = {}
    for i in items:
        cells.setdefault((i["x0"], i["y0"]), []).append(i)
    out = []
    for group in cells.values():
        if any(grid.day_of(i["text"]) is not None for i in group):
            out += group
        else:
            out += [{**i, "y0": i["y0"] + n * 1e-4, "order": i["order"]} for n, i in enumerate(group)]
    return out
