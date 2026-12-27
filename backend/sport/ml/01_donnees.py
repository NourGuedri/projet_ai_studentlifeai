# 01_donnees.py — Étape 1 du ML Pipeline : Collecte des données
#
# IMPORTANT (honnêteté scientifique) : il n'existe pas de jeu de données public qui relie le
# profil d'un étudiant tunisien, son temps libre et son programme sportif à l'abandon ou non.
# Nous générons donc un jeu de données SYNTHÉTIQUE, reproductible (graine fixe), dont les
# règles s'appuient sur les recommandations d'activité physique (OMS) et sur la littérature :
#   - on tient mieux un programme qui rentre dans le temps libre ;
#   - la progression doit être graduelle (volume et intensité adaptés au niveau) ;
#   - la charge d'études et le manque de sommeil augmentent le risque d'abandon.
# Le bruit (écart-type 7 %) imite la variabilité humaine. Les valeurs manquantes, doublons et
# valeurs aberrantes sont ajoutés exprès : ils servent à l'étape 2 (nettoyage).
# Les vraies données de l'application (séances faites / manquées, table Session) pourront
# remplacer ce jeu pour ré-entraîner les modèles plus tard.
#
# Cas d'usage (BF48 à BF50) : pour un étudiant donné, choisir le programme (séances par semaine,
# durée, intensité) qui atteint l'objectif ET qu'il a des chances de tenir (efficace et durable).
#
# Sortie : dataset/sport_raw.csv

# %% [1] Imports et paramètres
from pathlib import Path
import numpy as np
import pandas as pd

from sport_common import GOALS, LEVELS, EQUIPMENT, true_adherence, DROPOUT_BELOW

try:
    BASE = Path(__file__).resolve().parent
except NameError:                      # exécution cellule par cellule
    BASE = Path.cwd()
DATA_DIR = BASE / "dataset"
DATA_DIR.mkdir(exist_ok=True)

N = 4000
rng = np.random.default_rng(42)

# %% [2] Profils d'étudiants (distributions réalistes)
df = pd.DataFrame({
    "goal": rng.choice(GOALS, N, p=[0.30, 0.25, 0.20, 0.25]),
    "level": rng.choice(LEVELS, N, p=[0.50, 0.35, 0.15]),
    "equipment": rng.choice(EQUIPMENT, N, p=[0.50, 0.30, 0.20]),
    "age": np.clip(rng.normal(22, 2.5, N), 18, 35).round().astype(int),
    "study_hours_week": np.clip(rng.normal(28, 9, N), 5, 60).round(),
    "sleep_hours": np.clip(rng.normal(6.8, 1.0, N), 3.5, 10).round(1),
    "free_minutes_day": np.clip(rng.lognormal(np.log(55), 0.5, N), 15, 180).round(-1).astype(int),
})

# %% [3] Programme suivi : séances/semaine, durée, intensité (1 = très léger, 5 = très dur)
lvl = df["level"].map({l: i for i, l in enumerate(LEVELS)})
df["sessions_per_week"] = np.clip(rng.normal(3.2 + 0.5 * lvl, 1.2), 1, 6).round().astype(int)
minutes = np.clip(rng.normal(42, 16, N), 15, 90)
df["minutes_per_session"] = ((minutes / 5).round() * 5).astype(int)      # par pas de 5 min
df["intensity"] = np.clip(rng.normal(2.6 + 0.5 * lvl, 1.0), 1, 5).round().astype(int)

# %% [4] Résultats observés sur 4 semaines (les deux cibles)
rows = df.to_dict("records")
df["adherence"] = [round(true_adherence(r, rng), 1) for r in rows]
# Abandon : tirage aléatoire (pas un simple seuil) -> la probabilité monte quand l'adhérence baisse
p_drop = 1 / (1 + np.exp((df["adherence"] - DROPOUT_BELOW) / 9))
df["dropout"] = (rng.random(N) < p_drop).astype(int)

# %% [5] Saleté volontaire (réaliste) pour l'étape de nettoyage
miss = rng.random(N)
df.loc[miss < 0.03, "sleep_hours"] = np.nan                      # sommeil non renseigné (3 %)
df.loc[(miss > 0.5) & (miss < 0.52), "age"] = np.nan             # âge non renseigné (2 %)
out = rng.choice(N, 15, replace=False)
df.loc[out[:5], "age"] = 150                                     # erreurs de saisie
df.loc[out[5:10], "minutes_per_session"] = 600
df.loc[out[10:], "free_minutes_day"] = 0
df = pd.concat([df, df.sample(40, random_state=1)], ignore_index=True)   # doublons exacts

# %% [6] Aperçu + sauvegarde
print("Taille :", df.shape)
print(df.head())
print("\nAbandon (dropout) :\n", df["dropout"].value_counts(normalize=True).round(3))
print("\nAdhérence moyenne : %.1f %%" % df["adherence"].mean())
df.to_csv(DATA_DIR / "sport_raw.csv", index=False)
print("\nFichier enregistré :", DATA_DIR / "sport_raw.csv")
