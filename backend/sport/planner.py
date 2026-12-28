"""Génération du programme sportif : efficace ET durable (BF48), adaptation au manque de temps (BF49).

Principe :
  1. on déduit du profil un volume hebdomadaire visé (efficace) ;
  2. on teste tous les programmes possibles (séances/semaine x durée x intensité) qui tiennent dans le
     temps libre de l'étudiant, et le modèle de régression prédit pour chacun le % de séances qu'il tiendra ;
  3. on garde celui qui atteint le mieux le volume visé SANS dépasser un risque d'abandon (durable) ;
  4. on étale 4 semaines : 3 de progression douce + 1 d'allègement, avec des jours de repos.
Sans modèles ML, des règles simples prennent le relais (sans prédiction).
"""

from datetime import timedelta

from django.utils import timezone

from . import content, predictor

LEVELS = ["debutant", "intermediaire", "avance"]

# Volume hebdomadaire visé (minutes) : base de l'objectif x coefficient du niveau
# (repères OMS : 150 min/semaine d'activité modérée pour un adulte, davantage avec le niveau).
BASE_TARGET = {"perte_poids": 180, "endurance": 150, "force": 120, "bien_etre": 120}
LEVEL_FACTOR = {"debutant": 0.7, "intermediaire": 0.9, "avance": 1.1}
INTENSITIES = {"debutant": [1, 2, 3], "intermediaire": [2, 3, 4], "avance": [3, 4, 5]}

# Progression des 4 semaines : on monte doucement, puis on allège (récupération = durabilité)
WEEK_FACTORS = [0.9, 1.0, 1.1, 0.7]
MIN_SESSION = 15
GOOD_ADHERENCE = 70            # en dessous, le programme est jugé difficile à tenir
MAX_OVERSHOOT = 1.15           # jamais plus de 115 % du volume visé
COACH_MIN_SESSION = 30          # minutes par jour visées quand l'étudiant choisit son nombre de jours
GAP_WEIGHT = 60                # points d'adhérence « coûtés » par 100 % d'écart au volume visé


def weekly_target(goal, level):
    return round(BASE_TARGET[goal] * LEVEL_FACTOR[level])


def _round5(x):
    return max(MIN_SESSION, int(round(x / 5.0)) * 5)


def _features(profile, spw, minutes, intensity):
    return {"goal": profile["goal"], "level": profile["level"], "equipment": profile["equipment"],
            "age": profile["age"], "study_hours_week": profile["study_hours_week"],
            "sleep_hours": profile["sleep_hours"], "free_minutes_day": profile["free_minutes_day"],
            "sessions_per_week": spw, "minutes_per_session": minutes, "intensity": intensity}


def chosen_days(profile):
    """Nombre de jours par semaine demandé par l'étudiant (3, 4 ou 5), limité à ses jours disponibles.
    None = laisser l'IA choisir."""
    wanted = profile.get("days_per_week")
    if not wanted:
        return None
    available = len(profile.get("available_days") or range(7))
    return max(2, min(int(wanted), available))


def candidates(profile):
    """Tous les programmes qui tiennent dans le temps libre et dans les jours disponibles."""
    days = len(profile.get("available_days") or range(7))
    max_min = max(MIN_SESSION, min(90, int(profile["free_minutes_day"])))
    fixed = chosen_days(profile)
    if fixed:                                           # l'étudiant a décidé : l'IA règle durée et intensité
        spw_range = [fixed]
    else:
        # 3 séances minimum pour créer une habitude (2 seulement si l'étudiant n'a que 2 jours) ;
        # 4 maximum pour un débutant, 5 pour les autres : le repos fait partie du programme.
        spw_min = 3 if days >= 3 else 2
        spw_max = max(spw_min, min(4 if profile["level"] == "debutant" else 5, days))
        spw_range = range(spw_min, spw_max + 1)
    out = []
    for spw in spw_range:
        for minutes in range(MIN_SESSION, max_min + 1, 5):
            for intensity in INTENSITIES[profile["level"]]:
                out.append((spw, minutes, intensity))
    return out


def choose_plan(profile):
    """Retourne le programme choisi : dict(sessions_per_week, minutes_per_session, intensity, target,
    predicted_adherence, dropout_probability, high_dropout_risk, rationale, ml)."""
    target = weekly_target(profile["goal"], profile["level"])
    if chosen_days(profile):                            # 4-5 jours choisis : au moins ~30 min par jour pour un vrai programme
        target = max(target, chosen_days(profile) * COACH_MIN_SESSION)
    cands = [c for c in candidates(profile) if c[0] * c[1] <= target * MAX_OVERSHOOT]
    if not cands:                                       # temps libre très court : le plus petit programme
        cands = [(chosen_days(profile) or 2, MIN_SESSION, INTENSITIES[profile["level"]][0])]

    try:
        preds = predictor.predict_many([_features(profile, *c) for c in cands])
    except predictor.PredictorUnavailable:
        preds = None

    if preds is None:
        spw, minutes, intensity = _rule_based(profile, target)
        return _result(profile, target, spw, minutes, intensity, None,
                       ["Les modèles de prédiction ne sont pas disponibles : programme calculé par des règles simples."])

    def gap(c):
        return abs(c[0] * c[1] - target) / target

    scored = list(zip(cands, preds))
    def score(cp):
        # durable : la meilleure adhérence prévue ; efficace : une pénalité si on s'éloigne du volume visé
        return cp[1]["adherence"] - GAP_WEIGHT * gap(cp[0])

    feasible = [(c, p) for c, p in scored if not p["high_dropout_risk"] and p["adherence"] >= GOOD_ADHERENCE]
    if feasible:
        (spw, minutes, intensity), pred = max(feasible, key=score)
        why = ["Programme choisi parmi %d possibilités : le meilleur compromis entre votre objectif et les "
               "chances de le tenir dans la durée." % len(cands)]
    else:
        (spw, minutes, intensity), pred = max(scored, key=score)
        why = ["Votre emploi du temps est serré : aucun programme n'est confortable, voici le plus réaliste. "
               "Il vaut mieux faire peu mais régulièrement."]
    return _result(profile, target, spw, minutes, intensity, pred, why)


def _rule_based(profile, target):
    spw = chosen_days(profile) or (3 if profile["level"] == "debutant" else 4)
    spw = min(spw, max(2, len(profile.get("available_days") or range(7))))
    minutes = _round5(min(target / spw, profile["free_minutes_day"] * 0.75, 60))
    return spw, minutes, INTENSITIES[profile["level"]][1]


def _result(profile, target, spw, minutes, intensity, pred, why):
    rationale = list(why)
    weekly = spw * minutes
    rationale.append(f"{spw} séances de {minutes} min par semaine ({weekly} min) pour un objectif d'environ {target} min.")
    if chosen_days(profile):
        rationale.append(f"Vous avez choisi de vous entraîner {chosen_days(profile)} jours par semaine : "
                         "l'IA a réglé la durée et l'intensité de chaque jour pour que ce soit tenable.")
        if pred and pred["high_dropout_risk"]:
            rationale.append("Attention : avec votre emploi du temps, ce rythme est ambitieux. Si vous manquez de temps, "
                             "utilisez « Je manque de temps » ou choisissez un jour de moins.")
        elif spw >= 5 and profile["level"] == "debutant":
            rationale.append("5 jours, c'est beaucoup pour un débutant : les séances sont courtes et douces, "
                             "et vous pouvez passer à 4 jours à tout moment.")
    plan_days = " · ".join(f"Jour {i + 1} : {t}" for i, t in enumerate(content.split_summary(profile["goal"], spw)))
    rationale.append("Votre semaine type : " + plan_days + ".")
    if minutes <= profile["free_minutes_day"] * 0.8:
        rationale.append("Chaque séance reste sous 80 % de votre temps libre : c'est ce qui aide le plus à tenir dans la durée.")
    rationale.append("Effort ressenti conseillé : %s." % content.EFFORT_HINT[intensity])
    rationale.append("Progression : semaines 1 et 2 pour apprendre, semaine 3 un peu plus dure, "
                     "semaine 4 allégée (récupération) pour progresser sans s'épuiser.")
    return {
        "sessions_per_week": spw, "minutes_per_session": minutes, "intensity": intensity, "target": target,
        "predicted_adherence": pred["adherence"] if pred else None,
        "dropout_probability": pred["dropout_probability"] if pred else None,
        "high_dropout_risk": bool(pred and pred["high_dropout_risk"]),
        "rationale": rationale, "ml": pred is not None,
    }


# ---------------------------------------------------------------- calendrier des séances
def pick_dates(start, week_index, spw, available_days):
    """Dates des séances d'une semaine (7 jours à partir de start + 7*(week_index-1)), espacées
    régulièrement parmi les jours disponibles, pour laisser des jours de repos."""
    first = start + timedelta(days=7 * (week_index - 1))
    window = [first + timedelta(days=i) for i in range(7)]
    allowed = set(available_days) if available_days else set(range(7))
    pool = [d for d in window if d.weekday() in allowed]
    spw = min(spw, len(pool))
    if spw <= 0:
        return []
    if spw == 1:
        return [pool[len(pool) // 2]]
    picks = sorted({round(i * (len(pool) - 1) / (spw - 1)) for i in range(spw)})
    return [pool[i] for i in picks]


def _round_split(total, n):
    """Répartit `total` minutes en n parts entières (le reste va aux dernières), somme exacte."""
    base = total // n
    parts = [base] * n
    for i in range(total - base * n):
        parts[-1 - i] += 1
    return parts


def build_blocks(focus, equipment, level, goal, minutes, intensity, week=1):
    """Séance détaillée : échauffement + corps de séance + retour au calme, dont la durée totale = minutes.
    Chaque exercice indique séries, répétitions, repos, conseil du coach et variantes (plus facile / plus dur)."""
    warm = 3 if minutes < 25 else 5 if minutes < 45 else 8
    cool = 3 if minutes < 25 else 5
    main = minutes - warm - cool
    blocks = [{"kind": "warmup", "name": "Échauffement", "minutes": warm, "detail": content.warmup_detail(focus),
               "motion": "walk", "video": content.video_url("Échauffement")}]

    if focus in content.STRENGTH_FOCUS:
        pool = content.strength_exercises(focus, equipment)
        per_ex = content.seconds_per_exercise(goal, level, week) / 60.0
        n = max(2, min(len(pool), int(round(main / per_ex))))
        for ex, mins in zip(pool[:n], _round_split(main, n)):
            presc = content.prescription(goal, level, week, hold=ex["hold"])
            blocks.append({"kind": "exercise", "name": ex["name"], "minutes": mins, "detail": presc["detail"],
                           "sets": presc["sets"], "reps": presc["reps"], "rest_s": presc["rest_s"],
                           "tip": ex["tip"], "easier": ex["easier"], "harder": ex["harder"],
                           "key": ex["key"], "motion": ex["motion"], "muscles": ex["muscles"], "video": ex["video"]})
    elif focus == "mobilite":
        n = max(3, min(len(content.MOBILITY), main // 3))
        for idx, ((name, how), mins) in enumerate(zip(content.MOBILITY[:n], _round_split(main, n))):
            blocks.append({"kind": "stretch", "name": name, "minutes": mins,
                           "detail": "Tenir 30 s de chaque côté, sans douleur.", "tip": how,
                           "motion": content.MOBILITY_MOTIONS[idx], "video": content.video_url(name)})
    elif focus == "cardio_fractionne" and main >= 12:
        activity = content.CARDIO_INTERVAL.get(equipment, content.CARDIO_INTERVAL["aucun"])
        activity = activity[(week - 1) % len(activity)]
        hard, easy = content.INTERVALS[level]
        rounds = max(3, int(main * 60 // (hard + easy)))
        blocks.append({"kind": "cardio", "name": f"Fractionné : {activity}", "minutes": main,
                       "detail": f"{rounds} répétitions : {_fmt_seconds(hard)} d'effort soutenu, puis {_fmt_seconds(easy)} de récupération lente. "
                                 f"Effort : {content.EFFORT_HINT[min(5, intensity + 1)]} pendant l'effort.",
                       "sets": rounds, "tip": "Commencez chaque effort à 80 % de votre vitesse : la dernière répétition doit rester propre.",
                       "motion": _cardio_motion(activity, "run"), "video": content.video_url(activity)})
    else:
        activity = content.CARDIO_STEADY.get(equipment, content.CARDIO_STEADY["aucun"])
        activity = activity[(week - 1) % len(activity)]
        blocks.append({"kind": "cardio", "name": f"Cardio continu : {activity}", "minutes": main,
                       "detail": f"Rythme régulier pendant {main} minutes. Effort : {content.EFFORT_HINT[intensity]}.",
                       "tip": "Si vous êtes débutant, alternez 2 minutes un peu plus vite et 2 minutes plus lentement.",
                       "motion": _cardio_motion(activity, "walk"), "video": content.video_url(activity)})
    blocks.append({"kind": "cooldown", "name": "Retour au calme", "minutes": cool,
                   "detail": "Marche lente, respiration profonde, étirements doux des muscles travaillés.",
                   "motion": "stretch", "video": content.video_url("Retour au calme étirements")})
    return blocks


def _cardio_motion(activity, default):
    """Animation du cardio d'après le texte de l'activité."""
    a = activity.lower()
    for words, motion in ((("corde",), "rope"), (("vélo", "velo"), "bike"), (("circuit", "jumping"), "jacks"),
                          (("rameur", "elliptique", "footing", "tapis"), "run"), (("marche", "escalier"), "walk")):
        if any(w in a for w in words):
            return motion
    return default


def _fmt_seconds(sec):
    return f"{sec // 60} min {sec % 60:02d} s" if sec >= 60 and sec % 60 else f"{sec // 60} min" if sec >= 60 else f"{sec} s"


def make_session_data(plan, date, week_index, nth, minutes, calorie_fn=None):
    """`nth` = rang de la séance dans la semaine (0 = premier jour d'entraînement)."""
    split = content.week_split(plan.goal, plan.sessions_per_week)
    focus = split[nth % len(split)]
    # pas de calories pour la mobilité : le modèle n'a pas de données sur des séances aussi douces
    kcal = calorie_fn(minutes) if calorie_fn and focus != "mobilite" else None
    return {
        "calories_estimate": kcal,
        "date": date, "week_index": week_index, "day_number": nth + 1, "focus": focus, "minutes": minutes,
        "intensity": plan.intensity,
        "title": f"Jour {nth + 1} — {content.FOCUS_TITLES[focus]}",
        "coach_note": content.coach_note(focus, week_index, plan.level),
        "blocks": build_blocks(focus, plan.equipment, plan.level, plan.goal, minutes, plan.intensity, week_index),
    }


def week_minutes(plan, week_index, free_minutes):
    factor = WEEK_FACTORS[(week_index - 1) % len(WEEK_FACTORS)]
    return min(_round5(plan.minutes_per_session * factor), max(MIN_SESSION, int(free_minutes)))


def schedule(plan, available_days, free_minutes, from_date=None, calorie_fn=None):
    """Séances du programme à partir de from_date (par défaut le début du programme)."""
    from_date = from_date or plan.start_date
    out = []
    for week in range(1, plan.weeks + 1):
        minutes = week_minutes(plan, week, free_minutes)
        for nth, date in enumerate(pick_dates(plan.start_date, week, plan.sessions_per_week, available_days)):
            if date >= from_date:
                out.append(make_session_data(plan, date, week, nth, minutes, calorie_fn))
    return out


def today():
    return timezone.localdate()
