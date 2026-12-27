# sport_predict.py — Chargement des modèles et prédiction pour un programme sportif
# Utilisé par Django via sport/predictor.py (import paresseux).
# Les modèles sont produits par train.py (dossier models/).

from functools import lru_cache
from pathlib import Path
import json

import joblib
import pandas as pd

from sport_common import FEATURES, GOALS, LEVELS, EQUIPMENT, RAW_NUM, add_features

MODELS_DIR = Path(__file__).resolve().parent / "models"


@lru_cache(maxsize=1)
def load():
    """Charge les deux modèles et leur fiche une seule fois."""
    regressor = joblib.load(MODELS_DIR / "adherence_regressor.joblib")
    classifier = joblib.load(MODELS_DIR / "dropout_classifier.joblib")
    with open(MODELS_DIR / "metrics.json", encoding="utf-8") as f:
        metrics = json.load(f)
    return regressor, classifier, metrics


def _frame(plans):
    """Liste de dict -> tableau de features (mêmes colonnes que l'entraînement)."""
    rows = []
    for p in plans:
        for key, allowed in (("goal", GOALS), ("level", LEVELS), ("equipment", EQUIPMENT)):
            if p.get(key) not in allowed:
                raise ValueError(f"Valeur non prise en charge pour {key} : {p.get(key)!r}")
        rows.append({k: p[k] for k in ["goal", "level", "equipment"] + RAW_NUM})
    return add_features(pd.DataFrame(rows))[FEATURES]


def predict_many(plans, threshold=None):
    """Prédit l'adhérence (%) et la probabilité d'abandon pour une liste de programmes."""
    regressor, classifier, metrics = load()
    frame = _frame(plans)
    thr = metrics["decision_threshold"] if threshold is None else float(threshold)
    adherence = regressor.predict(frame).clip(0, 100)
    proba = classifier.predict_proba(frame)[:, 1]
    return [{"adherence": round(float(a), 1), "dropout_probability": round(float(p), 2),
             "high_dropout_risk": bool(p >= thr), "threshold": thr}
            for a, p in zip(adherence, proba)]


def predict_plan(plan, threshold=None):
    return predict_many([plan], threshold)[0]


if __name__ == "__main__":
    print(predict_plan(dict(goal="endurance", level="debutant", equipment="aucun", age=21,
                            study_hours_week=25, sleep_hours=7, free_minutes_day=45,
                            sessions_per_week=3, minutes_per_session=30, intensity=2)))


# ---------------------------------------------------------------- modèles « données réelles » (gym)
@lru_cache(maxsize=1)
def load_gym_models():
    calories = joblib.load(MODELS_DIR / "gym_calories.joblib")
    level = joblib.load(MODELS_DIR / "gym_level.joblib")
    with open(MODELS_DIR / "gym_metrics.json", encoding="utf-8") as f:
        metrics = json.load(f)
    return calories, level, metrics


def predict_calories(gender, age, weight_kg, height_m, minutes, level, freq):
    """Calories (kcal) estimées pour une séance de `minutes` minutes (modèle de régression, données réelles).
    `level` : debutant / intermediaire / avance ; `freq` : séances par semaine."""
    if gender not in ("Male", "Female") or level not in LEVELS:
        raise ValueError("Sexe ou niveau non pris en charge.")
    calories, _, _ = load_gym_models()
    row = pd.DataFrame([{"gender": gender, "age": age, "weight_kg": weight_kg, "height_m": height_m,
                         "minutes": minutes, "experience": LEVELS.index(level) + 1, "freq": freq}])
    return max(0, int(round(float(calories.predict(row)[0]))))


def suggest_level(gender, age, weight_kg, height_m, freq, minutes):
    """Niveau suggéré (classification, données réelles) d'après les habitudes actuelles."""
    if gender not in ("Male", "Female"):
        raise ValueError("Sexe non pris en charge.")
    _, level, metrics = load_gym_models()
    row = pd.DataFrame([{"gender": gender, "age": age, "weight_kg": weight_kg, "height_m": height_m,
                         "bmi": weight_kg / height_m ** 2, "freq": freq, "minutes": minutes}])
    proba = level.predict_proba(row)[0]
    classes = metrics["level"]["classes"]
    best = int(proba.argmax())
    return {"level": classes[best], "probabilities": {c: round(float(p), 2) for c, p in zip(classes, proba)}}
