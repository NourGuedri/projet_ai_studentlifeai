"""Objectif de poids : « 77 kg → 67 kg en 9 semaines ». On calcule le rythme (kg par semaine), on dit s'il est
réaliste, on suit l'avancement avec les pesées. Conseils généraux, sans valeur médicale."""
import math
from datetime import timedelta

from . import planner

LOSE_OK, LOSE_FAST = 0.75, 1.0          # kg par semaine
GAIN_OK, GAIN_FAST = 0.4, 0.6
LOSE_SAFE, GAIN_SAFE = 0.6, 0.35        # rythme conseillé quand on propose une durée plus longue
TOLERANCE = 0.5                          # kg d'écart toléré par rapport à la droite objectif
MIN_BMI = 18.5


def fmt(value, digits=1):
    text = f"{value:.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _start(profile, entries):
    if profile.target_start and profile.target_start_weight is not None:     # poids noté au début de l'objectif
        return profile.target_start_weight, profile.target_start
    anchor = profile.target_start or planner.today()
    after = [e for e in entries if e.date >= anchor]
    if after:
        e = min(after, key=lambda x: (x.date, x.id))
        return e.weight_kg, e.date
    if entries:
        e = min(entries, key=lambda x: abs((x.date - anchor).days))
        return e.weight_kg, e.date
    return profile.weight_kg, anchor


def goal_payload(profile, entries):
    if profile is None or profile.target_weight_kg is None:
        return None
    entries = sorted(entries, key=lambda e: (e.date, e.id))
    start_weight, start_date = _start(profile, entries)
    if start_weight is None:
        return None
    target = profile.target_weight_kg
    weeks = profile.target_weeks
    current = entries[-1].weight_kg if entries else start_weight
    delta = target - start_weight
    total = abs(delta)
    direction = "maintain" if total < 1 else "lose" if delta < 0 else "gain"
    rate = round(total / weeks, 2) if weeks else None
    target_date = start_date + timedelta(weeks=weeks) if weeks else None

    status, suggested = "ok", None
    height = getattr(profile, "height_cm", None)
    if height and target / ((height / 100) ** 2) < MIN_BMI:
        status = "low_bmi"
    elif direction == "maintain":
        status = "ok"
    elif not weeks:
        status = "no_deadline"
    else:
        ok, fast = (LOSE_OK, LOSE_FAST) if direction == "lose" else (GAIN_OK, GAIN_FAST)
        status = "ok" if rate <= ok else "fast" if rate <= fast else "too_fast"
        if status != "ok":
            safe = LOSE_SAFE if direction == "lose" else GAIN_SAFE
            suggested = max(math.ceil(total / safe), weeks + 1)

    # avancement : part du chemin déjà faite, et position par rapport à la droite début -> objectif
    if total == 0 or direction == "maintain":
        percent = 100 if abs(current - target) <= 1 else 0
    else:
        percent = max(0, min(100, round(100 * (start_weight - current) / (start_weight - target))))
    remaining = 0.0 if (direction == "lose" and current <= target) or (direction == "gain" and current >= target) \
        else round(abs(current - target), 1)
    on_track = None
    if weeks and direction != "maintain" and len(entries) >= 2:
        elapsed = max(0, (planner.today() - start_date).days)
        expected = start_weight + delta * min(1.0, elapsed / (weeks * 7))
        on_track = current <= expected + TOLERANCE if direction == "lose" else current >= expected - TOLERANCE

    goal = {
        "start_weight": start_weight, "start_date": start_date.isoformat(), "current_weight": current,
        "target_weight": target, "target_weeks": weeks, "target_date": target_date.isoformat() if target_date else None,
        "direction": direction, "total_kg": round(total, 1), "kg_per_week": rate, "status": status,
        "suggested_weeks": suggested, "progress_percent": percent, "on_track": on_track, "remaining_kg": remaining,
    }
    goal["message"] = _message(goal)
    return goal


def _message(g):
    path = f"{fmt(g['start_weight'])} kg → {fmt(g['target_weight'])} kg"
    safe = "Une perte durable se situe autour de 0,5 à 0,75 kg par semaine : plus vite, on perd surtout du muscle et de la motivation."
    if g["status"] == "low_bmi":
        return (f"{path} : cet objectif est bas pour votre taille. Choisissez un poids plus confortable, ou parlez-en à un "
                "médecin ou à un diététicien. Votre programme reste utile : il vise la forme, pas seulement la balance.")
    if g["direction"] == "maintain":
        return f"{path} : vous voulez garder votre poids. Le sport régulier et le sommeil suffisent, la régularité fait tout."
    if g["status"] == "no_deadline":
        return f"{path}, sans date limite. Bonne idée : fixez une durée réaliste et je vous dirai si le rythme est tenable."
    weeks, rate = g["target_weeks"], fmt(g["kg_per_week"])
    if g["status"] == "ok":
        return f"{path} en {weeks} semaines, soit {rate} kg par semaine : c'est un rythme réaliste. " + (safe if g["direction"] == "lose" else "")
    word = "soutenu" if g["status"] == "fast" else "trop rapide pour durer"
    tail = f" Visez plutôt ≈{g['suggested_weeks']} semaines."
    if g["direction"] == "lose":
        return f"{path} en {weeks} semaines, soit {rate} kg par semaine : c'est {word}.{tail} {safe}"
    return (f"{path} en {weeks} semaines, soit {rate} kg par semaine : c'est {word} pour une prise de poids saine.{tail} "
            "Une prise durable se situe autour de 0,25 à 0,4 kg par semaine.")


def rationale_line(g):
    path = f"{fmt(g['start_weight'])} → {fmt(g['target_weight'])} kg"
    when = f" en {g['target_weeks']} semaines" if g["target_weeks"] else ""
    note = {"ok": "rythme réaliste", "fast": "rythme soutenu", "too_fast": f"rythme trop rapide, visez ≈{g['suggested_weeks']} semaines",
            "low_bmi": "objectif bas pour votre taille, à revoir avec un professionnel", "no_deadline": "sans date limite"}[g["status"]]
    return f"Objectif poids : {path}{when} ({note})."


def load_goal(user):
    from .models import SportProfile, WeightEntry
    profile = SportProfile.objects.filter(student=user).first()
    if profile is None or profile.target_weight_kg is None:
        return None
    return goal_payload(profile, list(WeightEntry.objects.filter(student=user)))
