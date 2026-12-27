# 10_gym_niveau.py — Pipeline 2, classification : niveau d'expérience (débutant / intermédiaire / avancé)
# Cours : ch. 4 (régression logistique multinomiale, SVM et noyaux, découpage 2/3 - 1/3) et ch. 3.
# Usage dans l'application : bouton « Estimer mon niveau » à partir des habitudes de l'étudiant
# (âge, sexe, poids, taille, séances par semaine, durée habituelle). Évite de se tromper de niveau
# (trop dur = abandon).

# %% [1] Imports et chargement
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.metrics import ConfusionMatrixDisplay
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

from sport_gym import load_gym, multiclass_metrics, LVL_FEATURES
from sport_gym_zoo import level_models

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
FIG_DIR, MODELS_DIR = BASE / "figures", BASE / "models"
FIG_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

df = load_gym()
X, y = df[LVL_FEATURES], df["experience"] - 1          # classes 0, 1, 2 (XGBoost l'exige)
print("Répartition des niveaux :\n", y.value_counts(normalize=True).sort_index().round(3))

# %% [2] Découpage du cours : 2/3 apprentissage, 1/3 test (stratifié)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=1 / 3, random_state=42, stratify=y)

# %% [3] Entraînement + mesure sur le test
rows = []
for name, model in level_models().items():
    model.fit(X_train, y_train)
    rows.append({"modèle": name, **{k: round(v, 3) for k, v in multiclass_metrics(y_test, model.predict(X_test)).items()}})
holdout = pd.DataFrame(rows)
print(holdout.to_string(index=False))

# %% [4] Validation croisée stratifiée 5 plis
skf = StratifiedKFold(5, shuffle=True, random_state=42)
rows = []
for name, model in level_models().items():
    rows.append({"modèle": name, **{k: round(v, 3) for k, v in multiclass_metrics(
        y, cross_val_predict(clone(model), X, y, cv=skf)).items()}})
cv = pd.DataFrame(rows)
print("\nValidation croisée 5 plis :\n", cv.to_string(index=False))

# %% [5] Choix : meilleur F1 (macro) ; à égalité (< 1 point), le premier de la liste (le plus simple)
best_f1 = cv["F1"].max()
best = cv[cv["F1"] >= best_f1 - 0.01]["modèle"].iloc[0]
print("\nModèle retenu :", best)

# %% [6] Matrice de confusion + sauvegarde
fig, ax = plt.subplots(figsize=(5, 4.4))
ConfusionMatrixDisplay.from_estimator(clone(level_models()[best]).fit(X_train, y_train), X_test, y_test,
                                      display_labels=["débutant", "intermédiaire", "avancé"], cmap="Blues", ax=ax, colorbar=False)
ax.set_title(f"Matrice de confusion — {best}")
plt.tight_layout(); plt.savefig(FIG_DIR / "10_gym_niveau.png", dpi=110); plt.close()
with open(MODELS_DIR / "gym_level_evaluation.json", "w", encoding="utf-8") as f:
    json.dump({"best": best, "holdout": holdout.to_dict("records"), "kfold": cv.to_dict("records")},
              f, ensure_ascii=False, indent=2)
holdout.to_csv(MODELS_DIR / "gym_level_results.csv", index=False)
print("Fichiers enregistrés dans models/ et figures/")
