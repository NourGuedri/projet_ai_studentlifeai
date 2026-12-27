# 03_features.py — Étape 3 du ML Pipeline : Feature extraction & selection
# Entrée : dataset/sport_clean.csv  ->  Sortie : dataset/sport_features.csv

# %% [1] Imports et chargement
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")                  # enregistre les graphiques dans figures/ sans ouvrir de fenêtre
import matplotlib.pyplot as plt

from sport_common import CAT, RAW_NUM, DERIVED, FEATURES, TARGET_REG, TARGET_CLF, add_features

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
DATA_DIR = BASE / "dataset"
FIG_DIR = BASE / "figures"
FIG_DIR.mkdir(exist_ok=True)

data = pd.read_csv(DATA_DIR / "sport_clean.csv")

# %% [2] Extraction : 5 variables calculées (voir sport_common.add_features)
data = add_features(data)
print("Nouvelles variables :", DERIVED)

# %% [3] Corrélation de chaque variable numérique avec les deux cibles
corr = data[RAW_NUM + DERIVED + [TARGET_REG, TARGET_CLF]].corr()[[TARGET_REG, TARGET_CLF]].drop([TARGET_REG, TARGET_CLF])
print("\nCorrélation avec les cibles :\n", corr.round(2).sort_values(TARGET_REG))

# %% [4] Graphiques : ce qui explique l'adhérence
fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
data.plot.scatter(x="time_ratio", y=TARGET_REG, alpha=.25, ax=axes[0], title="Séance longue / temps libre → adhérence")
data.groupby("sessions_per_week")[TARGET_REG].mean().plot.bar(ax=axes[1], title="Adhérence moyenne par séances/semaine")
data.groupby("level")[TARGET_REG].mean().plot.bar(ax=axes[2], title="Adhérence moyenne par niveau")
plt.tight_layout()
plt.savefig(FIG_DIR / "03_features.png", dpi=110)
plt.close()

# %% [5] Sélection : toutes les variables sont gardées
# Aucune ne fuit l'avenir : tout est connu AVANT de commencer le programme.
# (adherence est la cible A ; dropout est la cible B : jamais utilisées comme entrées.)
final = data[FEATURES + [TARGET_REG, TARGET_CLF]]
print("\nJeu final :", final.shape)
print("Classes dropout :\n", final[TARGET_CLF].value_counts(normalize=True).round(3))

# %% [6] Sauvegarde
final.to_csv(DATA_DIR / "sport_features.csv", index=False)
print("\nFichier enregistré :", DATA_DIR / "sport_features.csv")
