# sport_gym.py — Partie 2 du ML sport : modèles construits sur des DONNÉES RÉELLES de salle de sport
# (Kaggle « Gym Members Exercise Dataset », 973 adhérents, mesures de séances).
# Deux modèles : calories brûlées par séance (régression) et niveau d'expérience (classification).
#
# Limites à connaître :
#  - adhérents de salle de 18 à 59 ans (moyenne 39 ans), pas des étudiants tunisiens ;
#  - séances de 30 à 120 min : en dessous de 30 min, la régression linéaire extrapole (les arbres, non) ;
#  - le type de séance (Yoga, HIIT…) n'a AUCUN lien mesurable avec les calories ni le niveau dans ces
#    données (voir 08_gym_exploration.py) : il n'est donc pas utilisé.

from pathlib import Path
import numpy as np
import pandas as pd

GYM_CSV = Path(__file__).resolve().parent / "gym_data" / "gym_members_exercise_tracking.csv"

RENAME = {"Age": "age", "Gender": "gender", "Weight (kg)": "weight_kg", "Height (m)": "height_m",
          "Max_BPM": "max_bpm", "Avg_BPM": "avg_bpm", "Resting_BPM": "resting_bpm",
          "Session_Duration (hours)": "hours", "Calories_Burned": "calories", "Workout_Type": "workout_type",
          "Fat_Percentage": "fat_pct", "Water_Intake (liters)": "water_l",
          "Workout_Frequency (days/week)": "freq", "Experience_Level": "experience", "BMI": "bmi"}

GENDERS = ["Male", "Female"]
LEVEL_NAMES = {1: "debutant", 2: "intermediaire", 3: "avance"}   # Experience_Level 1, 2, 3

# Calories : uniquement des variables connues AVANT la séance (pas le rythme cardiaque, pas le % de graisse)
CAL_CAT = ["gender"]
CAL_NUM = ["age", "weight_kg", "height_m", "minutes", "experience", "freq"]
CAL_FEATURES = CAL_CAT + CAL_NUM
# Niveau : habitudes actuelles de l'étudiant (aucune mesure de salle nécessaire)
LVL_CAT = ["gender"]
LVL_NUM = ["age", "weight_kg", "height_m", "bmi", "freq", "minutes"]
LVL_FEATURES = LVL_CAT + LVL_NUM


def load_gym():
    """Charge le CSV, renomme les colonnes, ajoute `minutes` et `bmi` recalculé."""
    df = pd.read_csv(GYM_CSV).rename(columns=RENAME)
    df["minutes"] = (df["hours"] * 60).round()
    df["bmi"] = (df["weight_kg"] / df["height_m"] ** 2).round(2)
    return df


def make_preprocessor(cat, num, scale=True):
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    return ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), cat),
                              ("num", StandardScaler() if scale else "passthrough", num)], sparse_threshold=0)


def multiclass_metrics(y_true, y_pred):
    """Métriques du chapitre IV pour 3 classes : accuracy + précision/rappel/F1 moyennés (macro)."""
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
    return {"Accuracy": accuracy_score(y_true, y_pred),
            "Precision": precision_score(y_true, y_pred, average="macro", zero_division=0),
            "Recall": recall_score(y_true, y_pred, average="macro", zero_division=0),
            "F1": f1_score(y_true, y_pred, average="macro", zero_division=0)}
