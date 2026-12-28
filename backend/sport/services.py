"""Programme sportif : création, adaptation (BF49), suivi des séances (BF50), agenda."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from notifications.services import notify

from . import planner, predictor
from . import weightgoal
from .models import Session, SportProfile, TrainingPlan, WeightEntry

PROFILE_FIELDS = ["goal", "level", "equipment", "age", "study_hours_week", "sleep_hours",
                  "free_minutes_day", "available_days", "gender", "weight_kg", "height_cm", "days_per_week", "reminders_enabled",
                  "target_weight_kg", "target_weeks"]
LOW_RATE = 0.5                 # en dessous de 50 % de séances faites sur la semaine : on propose d'alléger
SHORT_FACTOR = 0.7             # adaptation : séances ramenées à 70 % quand le temps manque


def profile_dict(profile):
    d = {f: getattr(profile, f) for f in PROFILE_FIELDS}
    d["available_days"] = list(d["available_days"] or range(7))
    return d


def calorie_fn(pdata, plan):
    """Fonction minutes -> kcal pour ce profil (None si poids, taille ou sexe manquent)."""
    if not (pdata.get("gender") and pdata.get("weight_kg") and pdata.get("height_cm")):
        return None
    cache = {}

    def fn(minutes):
        if minutes not in cache:
            cache[minutes] = predictor.estimate_calories(pdata, minutes, plan.level, plan.sessions_per_week)
        return cache[minutes]
    return fn


def weekly_kcal(plan):
    """Calories d'une semaine type (semaine 2, sans allègement), None si non estimées."""
    values = [s.calories_estimate for s in plan.sessions.filter(week_index=2) if s.calories_estimate]
    return sum(values) or None


def save_profile(student, data):
    profile, _ = SportProfile.objects.get_or_create(student=student)
    before = (profile.target_weight_kg, profile.target_weeks, profile.weight_kg)
    for field in PROFILE_FIELDS:
        if field in data:
            setattr(profile, field, data[field])
    after = (profile.target_weight_kg, profile.target_weeks, profile.weight_kg)
    if profile.target_weight_kg is None:
        profile.target_weeks = None
        profile.target_start = None
        profile.target_start_weight = None
    elif after != before or profile.target_start is None:
        profile.target_start = planner.today()                  # l'objectif (re)commence aujourd'hui
        profile.target_start_weight = profile.weight_kg
    profile.save()
    if profile.weight_kg is not None:                           # le poids du profil est aussi une pesée du jour
        WeightEntry.objects.update_or_create(student=student, date=planner.today(),
                                             defaults={"weight_kg": profile.weight_kg})
    return profile


@transaction.atomic
def create_plan(student, profile_data):
    """Enregistre le profil, remplace le programme actif et génère les séances (BF48)."""
    profile = save_profile(student, profile_data)
    pdata = profile_dict(profile)
    choice = planner.choose_plan(pdata)

    TrainingPlan.objects.filter(student=student, active=True).update(active=False)
    plan = TrainingPlan.objects.create(
        student=student, goal=profile.goal, level=profile.level, equipment=profile.equipment,
        sessions_per_week=choice["sessions_per_week"], minutes_per_session=choice["minutes_per_session"],
        intensity=choice["intensity"], weekly_target_min=choice["target"],
        predicted_adherence=choice["predicted_adherence"], dropout_probability=choice["dropout_probability"],
        high_dropout_risk=choice["high_dropout_risk"], rationale=choice["rationale"],
        start_date=planner.today(),
    )
    _create_sessions(plan, pdata)
    plan.weekly_kcal = weekly_kcal(plan)
    goal = weightgoal.load_goal(student)
    if goal:
        plan.rationale = list(plan.rationale) + [weightgoal.rationale_line(goal)]
    plan.save(update_fields=["weekly_kcal", "rationale"])
    notify(student, "Votre programme sportif est prêt",
           f"{plan.sessions_per_week} séances de {plan.minutes_per_session} min par semaine pendant {plan.weeks} semaines.",
           link="/sport", kind="success")
    return plan


def _create_sessions(plan, pdata, from_date=None):
    Session.objects.bulk_create(
        Session(plan=plan, **data) for data in
        planner.schedule(plan, pdata["available_days"], pdata["free_minutes_day"], from_date,
                         calorie_fn(pdata, plan)))


@transaction.atomic
def adapt_plan(plan, free_minutes_day=None, available_days=None):
    """Manque de temps (BF49) : on recalcule les séances restantes avec le nouveau temps libre.
    Les séances déjà faites ou passées sont conservées."""
    profile = SportProfile.objects.get(student=plan.student)
    if free_minutes_day:
        profile.free_minutes_day = free_minutes_day
    else:                                                       # sans précision : 30 % de temps en moins
        profile.free_minutes_day = max(planner.MIN_SESSION, int(plan.minutes_per_session * SHORT_FACTOR))
    if available_days is not None:
        profile.available_days = available_days
    profile.save()

    pdata = profile_dict(profile)
    choice = planner.choose_plan(pdata)
    plan.sessions_per_week = choice["sessions_per_week"]
    plan.minutes_per_session = choice["minutes_per_session"]
    plan.intensity = choice["intensity"]
    plan.predicted_adherence = choice["predicted_adherence"]
    plan.dropout_probability = choice["dropout_probability"]
    plan.high_dropout_risk = choice["high_dropout_risk"]
    plan.rationale = ["Programme allégé car le temps libre a diminué."] + choice["rationale"]
    plan.adaptations += 1
    plan.save()

    today = planner.today()
    plan.sessions.filter(status="planned", date__gte=today).delete()
    _create_sessions(plan, pdata, from_date=today)
    plan.weekly_kcal = weekly_kcal(plan)
    plan.save(update_fields=["weekly_kcal"])
    notify(plan.student, "Programme adapté à votre emploi du temps",
           f"Désormais {plan.sessions_per_week} séances de {plan.minutes_per_session} min par semaine.",
           link="/sport", kind="info")
    return plan


# ---------------------------------------------------------------- suivi (BF50)
def complete(session, effort=None):
    session.status = "done"
    session.completed_at = timezone.now()
    session.perceived_effort = effort
    session.save(update_fields=["status", "completed_at", "perceived_effort"])
    return session


def skip(session):
    session.status = "skipped"
    session.completed_at = None
    session.save(update_fields=["status", "completed_at"])
    return session


def shorten(session, minutes):
    """Version courte de la séance : mieux vaut 15 minutes que rien."""
    session.original_minutes = session.original_minutes or session.minutes
    session.minutes = minutes
    session.blocks = planner.build_blocks(session.focus, session.plan.equipment, session.plan.level,
                                          session.plan.goal, minutes, session.intensity, session.week_index)
    fn = calorie_fn(profile_dict(SportProfile.objects.get(student=session.plan.student)), session.plan)
    if session.calories_estimate is not None and fn:
        session.calories_estimate = fn(minutes)
    session.save(update_fields=["minutes", "blocks", "original_minutes", "calories_estimate"])
    return session


def move(session, date):
    session.date = date
    session.save(update_fields=["date"])
    return session


def week_stats(plan):
    """Séances par semaine du programme : prévues, faites, passées volontairement, manquées."""
    today = planner.today()
    weeks = []
    for w in range(1, plan.weeks + 1):
        sessions = [s for s in plan.sessions.all() if s.week_index == w]
        due = [s for s in sessions if s.date <= today or s.status != "planned"]
        done = sum(1 for s in sessions if s.status == "done")
        skipped = sum(1 for s in sessions if s.status == "skipped")
        missed = sum(1 for s in sessions if s.is_missed)
        weeks.append({"week": w, "planned": len(sessions), "done": done, "skipped": skipped, "missed": missed,
                      "minutes_done": sum(s.minutes for s in sessions if s.status == "done"),
                      "rate": round(done / len(due), 2) if due else None})
    return weeks


def progress(plan):
    """Résumé du suivi + conseil d'adaptation si la semaine en cours se passe mal."""
    sessions = list(plan.sessions.all())
    today = planner.today()
    past = [s for s in sessions if s.date <= today]
    done = [s for s in sessions if s.status == "done"]

    streak = 0                                                  # séances faites d'affilée (les plus récentes)
    for s in sorted([s for s in past if s.date < today or s.status != "planned"], key=lambda s: s.date, reverse=True):
        if s.status != "done":
            break
        streak += 1

    recent = [s for s in past if s.date > today - timedelta(days=7) and (s.date < today or s.status != "planned")]
    recent_rate = round(sum(1 for s in recent if s.status == "done") / len(recent), 2) if len(recent) >= 2 else None
    suggest = recent_rate is not None and recent_rate < LOW_RATE
    return {
        "done_sessions": len(done), "planned_sessions": len(sessions),
        "done_minutes": sum(s.minutes for s in done),
        "streak": streak, "recent_rate": recent_rate, "suggest_adapt": suggest,
        "message": ("Cette semaine a été difficile : allégez le programme, mieux vaut des séances plus courtes "
                    "que d'abandonner.") if suggest else "",
        "weeks": week_stats(plan),
    }


def agenda(student, start, end):
    """Séances au format neutre {title, date, minutes, kind, status, link}, prêt pour un futur module
    Planning (même idée que common/tasks.py) : le sport s'intègre au planning général (BF49)."""
    qs = Session.objects.filter(plan__student=student, plan__active=True, date__range=(start, end))
    return [{"id": s.id, "title": s.title, "date": s.date.isoformat(), "minutes": s.minutes,
             "kind": "sport", "status": s.status, "link": "/sport"} for s in qs]
