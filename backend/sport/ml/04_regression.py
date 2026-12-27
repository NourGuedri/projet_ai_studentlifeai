# 04_regression.py — Étape 4 du ML Pipeline : Training (A) — Régression sur « adherence »
# Cours : chapitre II (régression linéaire, descente de gradient, métriques) et
#         chapitre III (arbre de décision, Random Forest, Boosting/XGBoost).
# Question : quel pourcentage de ses séances l'étudiant va-t-il réellement faire ?
# Entrée : dataset/sport_features.csv

# %% [1] Imports et chargement
from pathlib import Path
import time
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split

from sport_common import FEATURES, TARGET_REG, reg_metrics
from sport_zoo import regression_models

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
DATA_DIR, FIG_DIR, MODELS_DIR = BASE / "dataset", BASE / "figures", BASE / "models"
FIG_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

data = pd.read_csv(DATA_DIR / "sport_features.csv")
X, y = data[FEATURES], data[TARGET_REG]

# %% [2] Découpage du cours : 2/3 apprentissage, 1/3 test
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=1 / 3, random_state=42)
print("Train :", X_train.shape, "| Test :", X_test.shape)

# %% [3] Les modèles comparés (définis dans sport_zoo.py)
MODELS = regression_models()

# %% [4] Entraînement et mesure (train ET test : un grand écart = sur-apprentissage)
rows = []
for name, model in MODELS.items():
    t0 = time.time()
    model.fit(X_train, y_train)
    elapsed = time.time() - t0
    test = reg_metrics(y_test, model.predict(X_test))
    train = reg_metrics(y_train, model.predict(X_train))
    rows.append({"modèle": name, **{k: round(v, 3) for k, v in test.items()},
                 "R² train": round(train["R²"], 3), "temps (s)": round(elapsed, 2)})
results = pd.DataFrame(rows)
print(results.to_string(index=False))
results.to_csv(MODELS_DIR / "regression_results.csv", index=False)

# %% [5] Lecture des résultats (sur-apprentissage de l'arbre profond, voir chapitre III)
deep = results[results["modèle"] == "Arbre de décision (profondeur max)"].iloc[0]
print(f"\nArbre sans limite : R² train = {deep['R² train']} mais R² test = {deep['R²']} -> sur-apprentissage.")
print("Random Forest (bagging) et XGBoost (boosting) corrigent ce défaut.")

# %% [6] Graphique : réel vs prédit pour le meilleur modèle
best = results.sort_values("RMSE").iloc[0]["modèle"]
pred = MODELS[best].predict(X_test)
plt.figure(figsize=(5.5, 5.5))
plt.scatter(y_test, pred, alpha=.3, s=12)
plt.plot([0, 100], [0, 100], "r--")
plt.xlabel("Adhérence réelle (%)"); plt.ylabel("Adhérence prédite (%)")
plt.title(f"Réel vs prédit — {best}")
plt.tight_layout(); plt.savefig(FIG_DIR / "04_regression.png", dpi=110); plt.close()
print("Meilleur modèle (RMSE le plus bas) :", best)
