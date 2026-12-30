"""Reconstruit un emploi du temps à partir de textes positionnés (image, PDF ou Excel)."""
import re
import unicodedata
from statistics import median

DAY_NAMES = ["lundi lun monday mon", "mardi mar tuesday tue", "mercredi mer wednesday wed", "jeudi jeu thursday thu",
             "vendredi ven friday fri", "samedi sam saturday sat", "dimanche dim sunday sun"]
DAYS = {word: n for n, words in enumerate(DAY_NAMES) for word in words.split()}
RANGE = re.compile(r"(\d{1,2})\s*[h:]\s*(\d{2})?\s*(?:-|–|—|à|to)\s*(\d{1,2})\s*[h:]\s*(\d{2})?", re.I)
ROOM = re.compile(r"^(?:(?:salle|room|amphi|labo?)\b.*|[A-Z]{1,3}\s?-?\s?\d{1,4}[A-Z]?)$", re.I)
ACCENTS = {"donnees": "données", "avancee": "avancée", "avancees": "avancées", "inference": "inférence", "developpement": "développement",
           "reseaux": "réseaux", "reseau": "réseau", "securite": "sécurité", "ingenierie": "ingénierie", "systemes": "systèmes",
           "systeme": "système", "mathematiques": "mathématiques", "modelisation": "modélisation", "francais": "français"}


def plain(text):
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().strip()


def day_of(text):
    match = re.fullmatch(r"([a-z]+)\.?(\s+\d{1,2}([/.-]\d{1,2}){0,2})?", plain(text))
    return DAYS.get(match[1]) if match else None


def accent(text):
    def fix(match):
        word = match[0]
        new = ACCENTS.get(word.lower(), word)
        return new[0].upper() + new[1:] if word[0].isupper() else new
    return re.sub(r"[A-Za-z]+", fix, text)


def times(match):
    h1, m1, h2, m2 = match.groups()
    return f"{int(h1):02d}:{m1 or '00'}", f"{int(h2):02d}:{m2 or '00'}"


def cx(i):
    return (i["x0"] + i["x1"]) / 2


def cy(i):
    return (i["y0"] + i["y1"]) / 2


def blocks(cells, cluster):
    """Regroupe les lignes proches d'une même colonne. En Excel, une cellule = un bloc."""
    out = []
    for item in sorted(cells, key=lambda i: (i["y0"], i["x0"])):
        height = item["y1"] - item["y0"]
        if not cluster and out and abs(item["y0"] - out[-1][0]["y0"]) < 0.01:
            out[-1].append(item)
        elif cluster and out and item["y0"] - max(i["y1"] for i in out[-1]) <= 0.7 * height:
            out[-1].append(item)
        else:
            out.append([item])
    return out


def parse(items, cluster=True):
    heads = {}
    for item in sorted(items, key=lambda i: (i["y0"], i["x0"])):
        day = day_of(item["text"])
        if day is not None:
            heads.setdefault(day, item)
    if len(heads) < 2:
        return []
    xs, ys = [cx(h) for h in heads.values()], [cy(h) for h in heads.values()]
    if max(ys) - min(ys) > max(xs) - min(xs):  # jours en lignes : on transpose
        swap = lambda i: {**i, "x0": i["y0"], "x1": i["y1"], "y0": i["x0"], "y1": i["x1"], "order": (i["y0"], i["x0"])}
        items = [swap(i) for i in items]
        heads = {d: swap(h) for d, h in heads.items()}
        cluster = False
    centers = {d: cx(h) for d, h in heads.items()}
    ordered = sorted(centers.values())
    gap = median(b - a for a, b in zip(ordered, ordered[1:]))
    top = max(h["y1"] for h in heads.values())
    columns, axis = {d: [] for d in centers}, []
    for item in items:
        if item["y0"] < top - 0.01 or re.fullmatch(r"[\d/. ]+", item["text"]):
            continue
        day = min(centers, key=lambda d: abs(centers[d] - cx(item)))
        if cx(item) < ordered[0] - gap * 0.55:
            axis.append(item)
        elif abs(centers[day] - cx(item)) <= gap * 0.6:
            columns[day].append(item)
    rows = [(*times(m), cy(i), i["y0"], i["y1"]) for i in axis if (m := RANGE.search(i["text"]))]

    courses = []
    for day, cells in sorted(columns.items()):
        for block in blocks(cells, cluster):
            block.sort(key=lambda i: i.get("order", (i["y0"], i["x0"])))
            lines = [i["text"].strip() for i in block]
            found = [n for n, line in enumerate(lines) if RANGE.search(line)]
            warnings = []
            if found:
                n = found[0]
                start, end = times(RANGE.search(lines[n]))
                before = lines[:n] or [RANGE.sub("", line).strip(" .·-") for line in lines]
                after, association = lines[n + 1:], "horaire écrit dans la case"
                if len(found) > 1:
                    warnings.append("Plusieurs horaires dans cette case : vérifiez qu'il ne manque pas un cours.")
            else:
                low, high = min(i["y0"] for i in block), max(i["y1"] for i in block)
                inside = [r for r in rows if low <= r[2] <= high]
                if not inside and rows:
                    inside = [min(rows, key=lambda r: abs(r[2] - (low + high) / 2))]
                    if cluster:
                        warnings.append("Horaire déduit de la position : vérifiez la durée.")
                start, end = (inside[0][0], inside[-1][1]) if inside else ("", "")
                before, after, association = lines, [], "horaire déduit de la ligne"
            room = next((line.strip(" .·") for line in (after or before) if ROOM.match(line.strip(" .·"))), "")
            title = " ".join(x for x in before if x and x.strip(" .·") != room and not RANGE.search(x))
            if not title:
                continue
            scores = [i["conf"] for i in block if i.get("conf") is not None]
            courses.append({"title": accent(title), "weekday": day, "start": start, "end": end, "room": room,
                            "confidence": round(min(scores), 2) if scores else None,
                            "association": association, "warnings": warnings})
    return courses


def words(text):
    return {w.rstrip("s") for w in plain(text).replace("-", " ").split() if len(w) > 2 and w not in ("cour", "cours", "des", "les")}


def similar(a, b):
    x, y = words(a), words(b)
    return bool(x and y) and len(x & y) / min(len(x), len(y)) >= 0.6
