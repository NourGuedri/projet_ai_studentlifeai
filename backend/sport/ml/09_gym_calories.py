# 09_gym_calories.py — Pipeline 2, régression : calories brûlées par séance
# Cours : ch. 2 (régression linéaire, descente de gradient, métriques) et ch. 3 (arbre, forêt, XGBoost)
# Usage dans l'application : afficher les calories estimées de chaque séance (efficacité du programme).
# Variables connues AVANT la séance : sexe, âge, poids, taille, durée, niveau, fréquence.

# %% [1] Imports et chargement
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.model_selection import KFold, cross_val_predict, train_test_split

from sport_common import reg_metrics
from sport_gym import load_gym, CAL_FEATURES
from sport_gym_zoo import calories_models, CAL_ORDER

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
FIG_DIR, MODELS_DIR = BASE / "figures", BASE / "models"
FIG_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

df = load_gym()
X, y = df[CAL_FEATURES], df["calories"]

# %% [2] Découpage du cours : 2/3 apprentissage, 1/3 test
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=1 / 3, random_state=42)
print("Train :", X_train.shape, "| Test :", X_test.shape)

# %% [3] Entraînement + mesure sur le test (et R² train : un grand écart = sur-apprentissage)
rows = []
for name, model in calories_models().items():
    model.fit(X_train, y_train)
    test, train = reg_metrics(y_test, model.predict(X_test)), reg_metrics(y_train, model.predict(X_train))
    rows.append({"modèle": name, **{k: round(v, 3) for k, v in test.items()}, "R² train": round(train["R²"], 3)})
holdout = pd.DataFrame(rows)
print(holdout.to_string(index=False))

# %% [4] Validation croisée 5 plis (plus fiable : 973 lignes seulement)
kf = KFold(5, shuffle=True, random_state=42)
rows = []
for name, model in calories_models().items():
    pred = cross_val_predict(clone(model), X, y, cv=kf)
    rows.append({"modèle": name, **{k: round(v, 3) for k, v in reg_metrics(y, pred).items()}})
cv = pd.DataFrame(rows)
print("\nValidation croisée 5 plis :\n", cv.to_string(index=False))

# %% [5] Choix : meilleur RMSE ; si l'écart est < 2 %, on prend le modèle le plus SIMPLE (CAL_ORDER)
# Raison : l'application estime aussi des séances courtes (15 à 30 min) absentes des données ;
# une droite extrapole raisonnablement, un arbre reste « bloqué » sur la durée minimale vue (30 min).
best_rmse = cv[cv["modèle"] != "Baseline (moyenne)"]["RMSE"].min()
ok = cv[(cv["RMSE"] <= best_rmse * 1.02) & (cv["modèle"] != "Baseline (moyenne)")]
best = sorted(ok["modèle"], key=CAL_ORDER.index)[0]
print("\nModèle retenu :", best, "(RMSE %.1f kcal)" % cv.set_index("modèle").loc[best, "RMSE"])

# %% [6] Graphique réel vs prédit + sauvegarde
model = clone(calories_models()[best]).fit(X_train, y_train)
plt.figure(figsize=(5.5, 5.5))
plt.scatter(y_test, model.predict(X_test), alpha=.4, s=14)
plt.plot([y.min(), y.max()], [y.min(), y.max()], "r--")
plt.xlabel("Calories réelles"); plt.ylabel("Calories prédites"); plt.title(f"Réel vs prédit — {best}")
plt.tight_layout(); plt.savefig(FIG_DIR / "09_gym_calories.png", dpi=110); plt.close()
with open(MODELS_DIR / "gym_calories_evaluation.json", "w", encoding="utf-8") as f:
    json.dump({"best": best, "holdout": holdout.to_dict("records"), "kfold": cv.to_dict("records")},
              f, ensure_ascii=False, indent=2)
holdout.to_csv(MODELS_DIR / "gym_calories_results.csv", index=False)
print("Fichiers enregistrés dans models/ et figures/")
