"""Format commun, contrôle des valeurs, incertitudes et doublons."""
import re

from . import grid, readers


def clock(value):
    match = re.fullmatch(r"\s*(\d{1,2}):(\d{2})(?::00)?\s*", value or "")
    return f"{int(match[1]):02d}:{match[2]}" if match and int(match[1]) < 24 and int(match[2]) < 60 else ""


def extract(name, data):
    kind = readers.sniff(name, data)
    try:
        if kind == "pdf":
            courses, warnings = readers.read_pdf(data)
        elif kind == "xlsx":
            courses, warnings = readers.read_excel(data)
        else:
            from io import BytesIO

            from PIL import Image

            courses, warnings = readers.read_image(Image.open(BytesIO(data)))
    except readers.ImportFileError:
        raise
    except Exception:
        raise readers.ImportFileError("Fichier illisible ou endommagé.")
    if not courses:
        raise readers.ImportFileError("Aucun emploi du temps reconnu : les jours et les matières doivent être visibles. "
                                      "Essayez une photo nette, droite et complète, ou saisissez les cours.")
    spelling = {}  # entre deux lectures d'un même titre, garde celle qui a le plus d'espaces
    for c in courses:
        c["title"] = re.sub(r"([A-Za-zÀ-ÿ]{4,})(\d)$", r"\1 \2", c["title"])
        key = c["title"].replace(" ", "").casefold()
        spelling[key] = max(spelling.get(key, c["title"]), c["title"], key=lambda t: t.count(" "))
    for c in courses:
        c["title"] = spelling[c["title"].replace(" ", "").casefold()]
    seen, out, duplicates = set(), [], 0
    for c in courses:
        c["start"], c["end"], c["title"], c["room"] = clock(c["start"]), clock(c["end"]), c["title"][:150], c["room"][:60]
        if c["weekday"] is None:
            c["warnings"].append("Jour non reconnu.")
        if not c["start"] or not c["end"]:
            c["warnings"].append("Horaire absent ou illisible.")
        elif c["end"] <= c["start"]:
            c["warnings"].append("Horaires incohérents.")
        if c["confidence"] is not None and c["confidence"] < 0.85:
            c["warnings"].append("Texte peu lisible.")
        key = (grid.plain(c["title"]), c["weekday"], c["start"], c["end"])
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        out.append(c)
    for i, a in enumerate(out):
        if a["start"] and any(b["weekday"] == a["weekday"] and a["start"] < b["end"] and a["end"] > b["start"]
                              for j, b in enumerate(out) if i != j):
            a["warnings"].append("Chevauche un autre cours du fichier.")
    if duplicates:
        warnings.append(f"{duplicates} ligne(s) strictement identique(s) regroupée(s).")
    if any(c["confidence"] is not None for c in out):
        warnings.append("Lecture par OCR : vérifiez l'orthographe et les accents. Le score mesure le texte, pas le placement.")
    return {"courses": out, "warnings": list(dict.fromkeys(warnings))}
