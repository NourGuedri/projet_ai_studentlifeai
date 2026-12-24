"""Prédiction avec le modèle déjà sélectionné pendant l'entraînement (aucun réentraînement)."""
import joblib
import pandas as pd

from . import config


class ModelNotTrainedError(Exception):
    """Levée si aucun modèle n'a encore été entraîné/sélectionné."""


def _dir(task):
    return config.REGRESSION_DIR if task == "regression" else config.CLASSIFICATION_DIR


def load_selected(task: str) -> dict:
    """Charge le meilleur modèle sauvegardé : {"key","name","features","pipeline",...}."""
    path = _dir(task) / config.BEST_MODEL_FILE
    if not path.exists():
        raise ModelNotTrainedError(
            f"Aucun modèle sélectionné pour la {task}. "
            f"Lancez : python -m student_performance.ml.train_{task}"
        )
    return joblib.load(path)


def selected_features(task: str) -> list:
    return load_selected(task)["features"]


def predict_grade(inputs: dict) -> dict:
    bundle = load_selected("regression")
    row = pd.DataFrame([inputs])[bundle["features"]]
    grade = float(bundle["pipeline"].predict(row)[0])
    grade = max(0.0, min(20.0, grade))  # G3 est noté sur 20
    return {"predicted_grade": round(grade, 2), "model_key": bundle["key"], "model_name": bundle["name"]}


def predict_success(inputs: dict) -> dict:
    bundle = load_selected("classification")
    pipe = bundle["pipeline"]
    row = pd.DataFrame([inputs])[bundle["features"]]
    label = int(pipe.predict(row)[0])
    out = {"prediction": "Pass" if label == 1 else "Fail",
           "model_key": bundle["key"], "model_name": bundle["name"]}
    if hasattr(pipe, "predict_proba"):
        out["probability"] = float(pipe.predict_proba(row)[0][label])
    return out
