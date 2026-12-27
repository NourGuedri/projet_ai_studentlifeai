"""Pont entre Django et les modèles ML du sport (même principe que transport/predictor.py).

Les bibliothèques ML (pandas, scikit-learn, xgboost) ne sont importées qu'ici, à la demande :
sans elles ou sans modèles entraînés, le programme sportif est quand même généré par les règles
(sans prédiction d'adhérence).
"""

import importlib
import sys
from pathlib import Path

from django.conf import settings


class PredictorUnavailable(Exception):
    pass


def _module():
    # Les scripts du pipeline (sport_predict.py, sport_common.py…) s'importent entre eux sans préfixe de package.
    ml_dir = str(Path(__file__).resolve().parent / "ml")
    if ml_dir not in sys.path:
        sys.path.append(ml_dir)
    try:
        return importlib.import_module("sport_predict")
    except ImportError as exc:
        raise PredictorUnavailable(
            "Prédiction indisponible : bibliothèques ML manquantes (pandas, scikit-learn, xgboost).") from exc


def _threshold():
    return getattr(settings, "SPORT_RISK_THRESHOLD", None)


def predict_many(plans):
    """Adhérence (%) et risque d'abandon pour une liste de programmes (dict de features brutes)."""
    predict = _module()
    try:
        return predict.predict_many(plans, threshold=_threshold())
    except FileNotFoundError as exc:
        raise PredictorUnavailable(
            "Les modèles ne sont pas encore entraînés (lancer sport/ml/train.py).") from exc
    except ValueError as exc:
        raise PredictorUnavailable(str(exc)) from exc


def predict_one(plan):
    return predict_many([plan])[0]


GENDER_MAP = {"female": "Female", "male": "Male"}


def estimate_calories(profile, minutes, level, sessions_per_week):
    """Calories estimées d'une séance (régression sur données réelles). None si le profil est incomplet
    ou si les modèles ne sont pas disponibles : l'application fonctionne sans."""
    if not (profile.get("gender") in GENDER_MAP and profile.get("weight_kg") and profile.get("height_cm")):
        return None
    try:
        return _module().predict_calories(GENDER_MAP[profile["gender"]], profile["age"], profile["weight_kg"],
                                          profile["height_cm"] / 100, minutes, level, sessions_per_week)
    except (PredictorUnavailable, FileNotFoundError, ValueError):
        return None


def suggest_level(gender, age, weight_kg, height_cm, usual_sessions_week, usual_minutes):
    """Niveau suggéré d'après les habitudes actuelles. Hors du domaine des données (moins de 2 séances par
    semaine ou séances de moins de 30 min), la règle est simple : débutant."""
    if usual_sessions_week < 2 or usual_minutes < 30:
        return {"level": "debutant", "source": "regle"}
    try:
        res = _module().suggest_level(GENDER_MAP[gender], age, weight_kg, height_cm / 100,
                                      min(usual_sessions_week, 5), min(usual_minutes, 120))
    except FileNotFoundError as exc:
        raise PredictorUnavailable("Les modèles ne sont pas encore entraînés (lancer sport/ml/train_gym.py).") from exc
    except ImportError as exc:
        raise PredictorUnavailable("Bibliothèques ML manquantes.") from exc
    return {"level": res["level"], "source": "modele"}


def model_card():
    """Résumé des performances des modèles, affiché sur la page Sport."""
    try:
        metrics = _module().load()[2]
    except (PredictorUnavailable, FileNotFoundError):
        return None
    try:
        gym = _module().load_gym_models()[2]
    except (PredictorUnavailable, FileNotFoundError):
        gym = None
    reg = metrics["regression"]["kfold_5"]
    clf = metrics["classification"]["test_with_threshold"]
    return {
        "dataset": metrics["dataset"],
        "n_rows": metrics["n_rows"],
        "threshold": _threshold() or metrics["decision_threshold"],
        "regression": {"model": metrics["regression"]["model"], "mae": reg["MAE"], "rmse": reg["RMSE"], "r2": reg["R²"]},
        "classification": {"model": metrics["classification"]["model"], "f1": clf["F1"], "recall": clf["Recall"],
                           "precision": clf["Precision"], "auc": clf["AUC"]},
        "importance": metrics.get("importance", {}),
        "gym": gym and {
            "dataset": gym["dataset"], "n_rows": gym["n_rows"],
            "calories": {"model": gym["calories"]["model"], "mae": gym["calories"]["kfold_5"]["MAE"],
                         "r2": gym["calories"]["kfold_5"]["R²"]},
            "level": {"model": gym["level"]["model"], "accuracy": gym["level"]["kfold_5"]["Accuracy"],
                      "f1": gym["level"]["kfold_5"]["F1"]},
        },
    }
