"""Calcul des métriques (uniquement à partir de vraies prédictions)."""
import numpy as np
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix, explained_variance_score, f1_score, mean_absolute_error,
    mean_squared_error, precision_score, r2_score, recall_score,
)


def regression_metrics(y_true, y_pred) -> dict:
    mse = mean_squared_error(y_true, y_pred)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": float(mse),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred)),
        "explained_variance": float(explained_variance_score(y_true, y_pred)),
    }


def classification_metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        # [[TN, FP], [FN, TP]] ; classes : 0 = Fail, 1 = Pass
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
        # équivalent du classification_report vu en TP (par classe)
        "report": {
            name: {k: float(v) for k, v in vals.items()}
            for name, vals in classification_report(
                y_true, y_pred, labels=[0, 1], target_names=["Fail", "Pass"],
                output_dict=True, zero_division=0,
            ).items() if name in ("Fail", "Pass")
        },
    }
