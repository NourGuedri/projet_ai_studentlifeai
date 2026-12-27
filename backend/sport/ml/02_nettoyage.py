# 02_nettoyage.py — Étape 2 du ML Pipeline : Nettoyage des données
# Entrée : dataset/sport_raw.csv  ->  Sortie : dataset/sport_clean.csv

# %% [1] Imports et chargement
from pathlib import Path
import pandas as pd

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
DATA_DIR = BASE / "dataset"

data = pd.read_csv(DATA_DIR / "sport_raw.csv")
print("Taille brute :", data.shape)

# %% [2] Diagnostic : types, valeurs manquantes, doublons, statistiques
print("\nTypes :\n", data.dtypes)
print("\nValeurs manquantes :\n", data.isna().sum()[data.isna().sum() > 0])
print("\nDoublons exacts :", data.duplicated().sum())
print("\nStatistiques :\n", data.describe().round(1).T[["min", "mean", "max"]])

# %% [3] Doublons
data = data.drop_duplicates().reset_index(drop=True)

# %% [4] Valeurs aberrantes : bornes plausibles pour un étudiant
BOUNDS = {
    "age": (16, 40),
    "study_hours_week": (0, 70),
    "sleep_hours": (3, 12),
    "free_minutes_day": (10, 240),
    "sessions_per_week": (1, 7),
    "minutes_per_session": (10, 120),
    "intensity": (1, 5),
}
n0 = len(data)
for col, (lo, hi) in BOUNDS.items():
    bad = data[col].notna() & ~data[col].between(lo, hi)
    if bad.sum():
        print(f"{col}: {bad.sum()} valeur(s) hors de [{lo}, {hi}] supprimée(s)")
    data = data[~bad]
print("Lignes retirées :", n0 - len(data))

# %% [5] Valeurs manquantes : médiane (variables numériques), jamais la cible
# La médiane est robuste aux valeurs extrêmes (comme le MAE du cours). Les cibles ne sont
# jamais imputées : une ligne sans cible serait supprimée (ici il n'y en a aucune).
data = data.dropna(subset=["adherence", "dropout"])
for col in ["age", "sleep_hours"]:
    med = data[col].median()
    data[col] = data[col].fillna(med)
    print(f"{col}: manquants remplacés par la médiane = {med}")

data["dropout"] = data["dropout"].astype(int)
print("\nTaille propre :", data.shape, "| manquants restants :", int(data.isna().sum().sum()))

# %% [6] Sauvegarde
data.to_csv(DATA_DIR / "sport_clean.csv", index=False)
print("Fichier enregistré :", DATA_DIR / "sport_clean.csv")
