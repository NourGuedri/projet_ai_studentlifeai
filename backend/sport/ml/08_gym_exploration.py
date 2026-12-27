# 08_gym_exploration.py — Pipeline 2 (données RÉELLES), étapes 1-3 : collecte, nettoyage, analyse
# Jeu : « Gym Members Exercise Dataset » (Kaggle), fichier gym_data/gym_members_exercise_tracking.csv
# (à citer dans le rapport ; vérifier la licence sur la page Kaggle du jeu de données).
# Question : que peut-on réellement prédire avec ces données ?

# %% [1] Imports et chargement
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedKFold, KFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

from sport_gym import load_gym, make_preprocessor, CAL_CAT, CAL_NUM

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
FIG_DIR = BASE / "figures"
FIG_DIR.mkdir(exist_ok=True)

df = load_gym()
print("Taille :", df.shape)

# %% [2] Nettoyage : manquants, doublons, valeurs hors bornes plausibles
print("Valeurs manquantes :", int(df.isna().sum().sum()), "| doublons :", int(df.duplicated().sum()))
BOUNDS = {"age": (16, 70), "weight_kg": (30, 200), "height_m": (1.3, 2.2), "minutes": (10, 240),
          "freq": (1, 7), "calories": (50, 4000)}
n0 = len(df)
for col, (lo, hi) in BOUNDS.items():
    df = df[df[col].between(lo, hi)]
df = df.drop_duplicates().dropna().reset_index(drop=True)
print("Lignes retirées :", n0 - len(df), "-> il reste", len(df))
print("Âge moyen : %.1f ans (min %d, max %d) : ce sont des adhérents adultes, pas des étudiants" %
      (df.age.mean(), df.age.min(), df.age.max()))

# %% [3] Corrélations avec les calories brûlées
corr = df.select_dtypes("number").corr()["calories"].drop("calories").sort_values()
print("\nCorrélation avec calories :\n", corr.round(2))

# %% [4] Le type de séance (Yoga, HIIT, Cardio, Strength) sert-il à quelque chose ?
print("\nCalories moyennes par type :\n", df.groupby("workout_type")["calories"].mean().round(0))
X = df[["gender", "age", "weight_kg", "height_m", "minutes", "experience", "freq", "bmi", "fat_pct", "avg_bpm"]]
pipe = Pipeline([("pre", make_preprocessor(["gender"], list(X.columns[1:]), False)),
                 ("m", RandomForestClassifier(300, random_state=0))])
acc = cross_val_score(pipe, X, df["workout_type"], cv=StratifiedKFold(5, shuffle=True, random_state=0)).mean()
print(f"Prédire le type de séance : accuracy = {acc:.2f} (le hasard donne {1 / df.workout_type.nunique():.2f})")
print("-> le type de séance n'est pas prédictible avec ces données : on ne l'utilise pas.")

# %% [5] Graphiques
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
df.plot.scatter(x="minutes", y="calories", c="experience", cmap="viridis", alpha=.6, ax=ax[0], title="Calories selon la durée (couleur = niveau)")
df.groupby("experience")["calories"].mean().plot.bar(ax=ax[1], title="Calories moyennes par niveau (1 à 3)")
df.groupby("workout_type")["calories"].mean().plot.bar(ax=ax[2], title="Calories moyennes par type de séance")
plt.tight_layout(); plt.savefig(FIG_DIR / "08_gym_exploration.png", dpi=110); plt.close()
print("\nGraphique enregistré : figures/08_gym_exploration.png")
