# 06_evaluation.py — Étape 5 du ML Pipeline : Évaluation et choix des modèles
# - validation croisée 5 plis (plus fiable qu'un seul découpage)
# - choix du seuil de décision du classifieur (ne pas rater les abandons)
# - importance des variables (pour expliquer les conseils à l'étudiant)
# Entrée : dataset/sport_features.csv  ->  Sortie : models/evaluation.json, figures/06_*.png

# %% [1] Imports et chargement
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict, train_test_split

from sport_common import FEATURES, TARGET_REG, TARGET_CLF, reg_metrics, clf_metrics
from sport_zoo import regression_models, classification_models

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
DATA_DIR, FIG_DIR, MODELS_DIR = BASE / "dataset", BASE / "figures", BASE / "models"
FIG_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

data = pd.read_csv(DATA_DIR / "sport_features.csv")
X = data[FEATURES]

# %% [2] Régression : validation croisée 5 plis
kf = KFold(5, shuffle=True, random_state=42)
reg_rows = []
for name, model in regression_models().items():
    pred = cross_val_predict(clone(model), X, data[TARGET_REG], cv=kf)
    reg_rows.append({"modèle": name, **{k: round(v, 3) for k, v in reg_metrics(data[TARGET_REG], pred).items()}})
reg_cv = pd.DataFrame(reg_rows)
print("RÉGRESSION — validation croisée 5 plis\n", reg_cv.to_string(index=False))
best_reg = reg_cv.sort_values("RMSE").iloc[0]["modèle"]
print("\nMeilleur modèle de régression (RMSE) :", best_reg)

# %% [3] Classification : validation croisée stratifiée 5 plis (seuil 0,5)
skf = StratifiedKFold(5, shuffle=True, random_state=42)
y = data[TARGET_CLF]
pos_weight = (y == 0).sum() / (y == 1).sum()
clf_rows, oof = [], {}
for name, model in classification_models(pos_weight).items():
    proba = cross_val_predict(clone(model), X, y, cv=skf, method="predict_proba")[:, 1]
    oof[name] = proba
    m = clf_metrics(y, (proba >= 0.5).astype(int), proba)
    clf_rows.append({"modèle": name, **{k: round(v, 3) for k, v in m.items()}})
clf_cv = pd.DataFrame(clf_rows)
print("\nCLASSIFICATION — validation croisée 5 plis (seuil 0,5)\n", clf_cv.to_string(index=False))
best_clf = clf_cv.sort_values("F1", ascending=False).iloc[0]["modèle"]
print("\nMeilleur classifieur (F1 de la classe « abandon ») :", best_clf)

# %% [4] Seuil de décision : maximiser le F1 sur les prédictions hors-pli (jamais sur le test)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=1 / 3, random_state=42, stratify=y)
oof_train = cross_val_predict(clone(classification_models(pos_weight)[best_clf]), X_train, y_train,
                              cv=skf, method="predict_proba")[:, 1]
prec, rec, thr = precision_recall_curve(y_train, oof_train)
f1 = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
threshold = round(float(thr[f1.argmax()]), 2)
print(f"\nSeuil optimisé : {threshold} (F1 hors-pli = {f1.max():.3f})")

final = clone(classification_models(pos_weight)[best_clf]).fit(X_train, y_train)
proba_test = final.predict_proba(X_test)[:, 1]
thr_rows = []
for label, t in [("standard", 0.5), ("optimisé", threshold)]:
    m = clf_metrics(y_test, (proba_test >= t).astype(int), proba_test)
    thr_rows.append({"modèle": best_clf, "seuil": label, "valeur": t, **{k: round(v, 3) for k, v in m.items()}})
print(pd.DataFrame(thr_rows).to_string(index=False))

# %% [5] Importance des variables (permutation sur le jeu de test, régression)
reg_final = clone(regression_models()[best_reg]).fit(X_train, data.loc[X_train.index, TARGET_REG])
imp = permutation_importance(reg_final, X_test, data.loc[X_test.index, TARGET_REG], n_repeats=10, random_state=42)
importance = pd.Series(imp.importances_mean, index=FEATURES).sort_values(ascending=False)
print("\nImportance des variables :\n", importance.round(3).head(8))
importance.head(10)[::-1].plot.barh(figsize=(7, 4.5), title=f"Variables qui expliquent l'adhérence ({best_reg})")
plt.tight_layout(); plt.savefig(FIG_DIR / "06_importance.png", dpi=110); plt.close()

# %% [6] Courbe précision / rappel selon le seuil
plt.figure(figsize=(6, 4))
plt.plot(thr, prec[:-1], label="précision"); plt.plot(thr, rec[:-1], label="rappel")
plt.axvline(threshold, color="r", ls="--", label=f"seuil retenu {threshold}")
plt.xlabel("Seuil"); plt.legend(); plt.title("Précision / rappel selon le seuil")
plt.tight_layout(); plt.savefig(FIG_DIR / "06_seuil.png", dpi=110); plt.close()

# %% [7] Sauvegarde
with open(MODELS_DIR / "evaluation.json", "w", encoding="utf-8") as f:
    json.dump({
        "best_regression": best_reg,
        "best_classification": best_clf,
        "regression_kfold": reg_cv.to_dict("records"),
        "classification_kfold": clf_cv.to_dict("records"),
        "thresholds": thr_rows,
        "importance": {k: round(float(v), 4) for k, v in importance.head(10).items()},
    }, f, ensure_ascii=False, indent=2)
print("\nFichier enregistré :", MODELS_DIR / "evaluation.json")
