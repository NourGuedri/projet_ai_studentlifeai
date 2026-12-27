# sport_common.py — Constantes et fonctions partagées par le pipeline ML du sport et par Django.
# Un seul endroit pour les listes de colonnes : l'entraînement et la prédiction utilisent
# exactement les mêmes features (sinon le modèle recevrait des colonnes différentes).

import numpy as np
import pandas as pd

GOALS = ["perte_poids", "endurance", "force", "bien_etre"]
LEVELS = ["debutant", "intermediaire", "avance"]
EQUIPMENT = ["aucun", "halteres", "salle"]

# Variables saisies par l'étudiant ou choisies dans le programme
RAW_NUM = ["age", "study_hours_week", "sleep_hours", "free_minutes_day",
           "sessions_per_week", "minutes_per_session", "intensity"]
CAT = ["goal", "level", "equipment"]

# Variables calculées (étape 3 du pipeline) — voir add_features()
DERIVED = ["weekly_minutes", "time_ratio", "load_index", "study_overload", "sleep_debt"]
NUM = RAW_NUM + DERIVED
FEATURES = CAT + NUM

TARGET_REG = "adherence"          # % de séances réellement faites (régression)
TARGET_CLF = "dropout"            # 1 = abandon du programme dans les 4 semaines (classification)
DROPOUT_BELOW = 50                # adherence < 50 % = programme non tenu


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables calculées. Les colonnes d'entrée doivent contenir RAW_NUM."""
    df = df.copy()
    df["weekly_minutes"] = df["sessions_per_week"] * df["minutes_per_session"]
    # >1 : la séance dure plus que le temps libre déclaré (le plus gros risque d'abandon)
    df["time_ratio"] = df["minutes_per_session"] / df["free_minutes_day"].clip(lower=10)
    # volume x intensité : la "charge" hebdomadaire ressentie
    df["load_index"] = df["weekly_minutes"] * df["intensity"] / 100
    # heures d'études au-delà de 30 h/semaine, heures de sommeil manquantes sous 7 h
    df["study_overload"] = (df["study_hours_week"] - 30).clip(lower=0)
    df["sleep_debt"] = (7 - df["sleep_hours"]).clip(lower=0)
    return df


def level_index(level: str) -> int:
    return LEVELS.index(level)


def true_adherence(row: dict, rng=None) -> float:
    """
    Règle de génération du jeu de données (voir 01_donnees.py) : adhérence « théorique » en %.
    Inspirée des recommandations d'activité physique (OMS : 150 à 300 min/semaine, progression
    progressive) : on tient mieux un programme court, adapté au niveau et compatible avec la charge
    d'études et le sommeil.
    """
    lvl = level_index(row["level"])
    a = 88.0
    # 1. la séance doit tenir dans le temps libre
    a -= 38 * max(0.0, row["minutes_per_session"] / max(row["free_minutes_day"], 10) - 0.8)
    # 2. trop de séances pour le niveau (débutant : 3 max, intermédiaire : 4, avancé : 5)
    a -= 7 * max(0, row["sessions_per_week"] - (3 + lvl))
    # 3. intensité trop forte pour le niveau
    a -= 9 * max(0, row["intensity"] - (lvl + 2))
    # 4. volume hebdomadaire trop élevé pour le niveau (minutes)
    a -= 0.08 * max(0.0, row["sessions_per_week"] * row["minutes_per_session"] - (150 + 60 * lvl))
    # 5. études très chargées et manque de sommeil
    a -= 0.55 * max(0.0, row["study_hours_week"] - 30)
    a -= 4.5 * max(0.0, 7 - row["sleep_hours"])
    # 6. motivation : une seule séance par semaine ne crée pas d'habitude
    if row["sessions_per_week"] == 1:
        a -= 12
    # 7. matériel : sans rien, l'objectif force est moins motivant ; la salle aide les avancés
    if row["goal"] == "force" and row["equipment"] == "aucun":
        a -= 6
    if row["equipment"] == "salle" and lvl == 2:
        a += 3
    if rng is not None:
        a += rng.normal(0, 7)
    return float(np.clip(a, 0, 100))


def make_preprocessor(scale=True):
    """Encodage des catégories (one-hot) + mise à l'échelle des nombres (utile à la régression
    linéaire, à la descente de gradient, à la régression logistique et au SVM ; inutile aux arbres)."""
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.pipeline import Pipeline  # noqa: F401  (réexporté pour les scripts)
    num = StandardScaler() if scale else "passthrough"
    return ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore"), CAT), ("num", num, NUM)],
        sparse_threshold=0,
    )


def reg_metrics(y_true, y_pred):
    """Métriques du chapitre II (régression) : RMSE, MAE, MSE, MAPE, EV (+ R²)."""
    from sklearn.metrics import (explained_variance_score, mean_absolute_error,
                                 mean_squared_error, r2_score)
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mse = mean_squared_error(y_true, y_pred)
    nz = y_true >= 5      # MAPE divise par la valeur réelle : on ignore les adhérences quasi nulles
    mape = float(np.mean(np.abs((y_true[nz] - y_pred[nz]) / y_true[nz])) * 100)
    return {"RMSE": float(np.sqrt(mse)), "MAE": float(mean_absolute_error(y_true, y_pred)),
            "MSE": float(mse), "MAPE": mape,
            "EV": float(explained_variance_score(y_true, y_pred)), "R²": float(r2_score(y_true, y_pred))}


def clf_metrics(y_true, y_pred, y_score=None):
    """Métriques du chapitre IV (classification) : accuracy, précision, rappel, F1, AUC."""
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
    out = {"Accuracy": accuracy_score(y_true, y_pred),
           "Precision": precision_score(y_true, y_pred, zero_division=0),
           "Recall": recall_score(y_true, y_pred, zero_division=0),
           "F1": f1_score(y_true, y_pred, zero_division=0)}
    if y_score is not None:
        out["AUC"] = roc_auc_score(y_true, y_score)
    return {k: float(v) for k, v in out.items()}
