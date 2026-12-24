"""Lecture des résultats RÉELS (metrics.json produits par l'entraînement) et statistiques du dataset."""
import json

import pandas as pd

from .fields import field_specs
from .ml import config
from .ml.preprocessing import load_dataset, missing_values_report


class ResourceNotAvailable(Exception):
    """Dataset ou métriques absents (entraînement non effectué)."""


def load_metrics(task: str) -> dict:
    directory = config.REGRESSION_DIR if task == "regression" else config.CLASSIFICATION_DIR
    path = directory / "metrics.json"
    if not path.exists():
        raise ResourceNotAvailable(
            f"Aucun résultat pour la {task}. Lancez : python -m student_performance.ml.train_{task}"
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _dataset() -> pd.DataFrame:
    try:
        return load_dataset()
    except FileNotFoundError as exc:
        raise ResourceNotAvailable(str(exc)) from exc


def dataset_summary() -> dict:
    df = _dataset()
    g3 = df[config.TARGET]
    passed = int((g3 >= config.PASS_THRESHOLD).sum())  # calculé en mémoire, aucune colonne ajoutée
    minority_share = min(passed, len(df) - passed) / len(df)  # équivalent de Label.value_counts() vu en TP
    return {
        "n_students": int(len(df)),
        "n_columns": int(df.shape[1]),
        "columns": df.columns.tolist(),
        "missing_values": missing_values_report(df),
        "grade_stats": {
            "mean": round(float(g3.mean()), 2), "median": float(g3.median()),
            "std": round(float(g3.std()), 2), "min": int(g3.min()), "max": int(g3.max()),
        },
        "pass_fail": {"pass": passed, "fail": int(len(df) - passed), "threshold": config.PASS_THRESHOLD},
        "pass_rate": round(passed / len(df), 4),
        "balance": {"minority_share": round(minority_share, 4), "is_balanced": minority_share >= 0.4},
    }


def dataset_visualizations() -> dict:
    df = _dataset()
    g3 = df[config.TARGET]
    counts = g3.value_counts()
    grade_distribution = [{"grade": g, "count": int(counts.get(g, 0))} for g in range(0, 21)]

    by_study = df.groupby("studytime")[config.TARGET].agg(["mean", "count"]).reset_index()
    bins = pd.cut(df["absences"], [-1, 0, 5, 10, 20, 1000], labels=["0", "1-5", "6-10", "11-20", "21+"])
    by_abs = df.groupby(bins, observed=True)[config.TARGET].agg(["mean", "count"]).reset_index()

    numeric = df.select_dtypes("number").drop(columns=[config.TARGET])
    corr = numeric.corrwith(g3).dropna()
    corr = corr.reindex(corr.abs().sort_values(ascending=False).index).head(10)

    yes_no = {}
    for col in ("famsup", "activities", "higher"):
        grp = df.groupby(col)[config.TARGET].mean()
        yes_no[col] = {k: round(float(v), 2) for k, v in grp.items()}

    return {
        "grade_distribution": grade_distribution,
        "pass_fail": dataset_summary()["pass_fail"],
        "average_by_term": {k: round(float(df[k].mean()), 2) for k in ("G1", "G2", "G3")},
        "avg_g3_by_studytime": [
            {"studytime": int(r.studytime), "mean_g3": round(float(r["mean"]), 2), "count": int(r["count"])}
            for _, r in by_study.iterrows()
        ],
        "avg_g3_by_absences": [
            {"range": str(r["absences"]), "mean_g3": round(float(r["mean"]), 2), "count": int(r["count"])}
            for _, r in by_abs.iterrows()
        ],
        "avg_g3_by_category": yes_no,
        "correlation_with_g3": [{"feature": k, "correlation": round(float(v), 3)} for k, v in corr.items()],
    }


def _selected(task: str, data: dict) -> dict:
    sel = data.get("selected")
    if not sel:
        raise ResourceNotAvailable(
            f"Résultats obsolètes pour la {task}. Relancez : python -m student_performance.ml.train_{task}"
        )
    return sel


def _table(models: dict, keys, selected_key: str) -> list:
    rows = []
    for key, m in models.items():
        row = {"key": key, "name": m["name"], **{k: m["test"][k] for k in keys}, "selected": key == selected_key}
        rows.append(row)
    return rows


def compare_models() -> dict:
    """Tableaux comparatifs. Le modèle « best » est celui retenu à l'entraînement (méthode Holdout : meilleure métrique sur le jeu de test)."""
    out = {}
    for task, keys in (("regression", ("mae", "mse", "rmse", "r2", "explained_variance")),
                       ("classification", ("accuracy", "precision", "recall", "f1"))):
        try:
            data = load_metrics(task)
            sel = _selected(task, data)
            out[task] = {
                "available": True,
                "models": _table(data["models"], keys, sel["key"]),
                "best": {"key": sel["key"], "name": sel["name"], "criterion": sel["criterion_label"],
                         "metric": sel["metric"], "score": sel["score"]},
            }
        except ResourceNotAvailable as exc:
            out[task] = {"available": False, "detail": str(exc)}
    return out


def models_overview(task: str) -> dict:
    """Modèles comparés, modèle sélectionné, et champs du formulaire du modèle sélectionné."""
    data = load_metrics(task)
    sel = _selected(task, data)
    models = []
    for key, m in data["models"].items():
        item = {"key": key, "name": m["name"], "features": m["features"], "test": m["test"],
                "selected": key == sel["key"]}
        if "test_predictions" in m:  # valeurs réelles vs prédites (graphique de régression)
            item["test_predictions"] = m["test_predictions"]
        models.append(item)
    extra = {k: data[k] for k in ("class_distribution", "classes") if k in data}
    return {"task": task, "n_samples": data["n_samples"], "split": data.get("split"), "selected": sel,
            "form_fields": field_specs(sel["features"]), "models": models, **extra}
