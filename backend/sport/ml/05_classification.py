# 05_classification.py — Étape 4 du ML Pipeline : Training (B) — Classification sur « dropout »
# Cours : chapitre IV (régression logistique binaire, SVM et noyaux linéaire / polynomial / RBF,
#         découpage 2/3 - 1/3, données déséquilibrées) + chapitre III (arbre, forêt, boosting).
# Question : cet étudiant risque-t-il d'abandonner le programme ? (1 = abandon)
# Entrée : dataset/sport_features.csv

# %% [1] Imports et chargement
from pathlib import Path
import time
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import ConfusionMatrixDisplay

from sport_common import FEATURES, TARGET_CLF, clf_metrics
from sport_zoo import classification_models

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
DATA_DIR, FIG_DIR, MODELS_DIR = BASE / "dataset", BASE / "figures", BASE / "models"
FIG_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

data = pd.read_csv(DATA_DIR / "sport_features.csv")
X, y = data[FEATURES], data[TARGET_CLF]
print("Répartition des classes :\n", y.value_counts(normalize=True).round(3))

# %% [2] Découpage du cours : 2/3 apprentissage, 1/3 test (stratifié : mêmes proportions de classes)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=1 / 3, random_state=42, stratify=y)
print("Train :", X_train.shape, "| Test :", X_test.shape)

# %% [3] Les modèles comparés (définis dans sport_zoo.py)
# Poids de la classe rare : nombre de « tient » / nombre d'« abandon » (pour XGBoost)
ratio = (y_train == 0).sum() / (y_train == 1).sum()
MODELS = classification_models(pos_weight=ratio)

# %% [4] Entraînement et mesure sur le test (seuil standard 0,5)
rows = []
for name, model in MODELS.items():
    t0 = time.time()
    model.fit(X_train, y_train)
    elapsed = time.time() - t0
    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    m = clf_metrics(y_test, pred, proba)
    rows.append({"modèle": name, **{k: round(v, 3) for k, v in m.items()}, "temps (s)": round(elapsed, 2)})
results = pd.DataFrame(rows)
print(results.to_string(index=False))
results.to_csv(MODELS_DIR / "classification_results.csv", index=False)

# %% [5] Lecture : l'accuracy seule est trompeuse quand les classes sont déséquilibrées
base = results.iloc[0]
print(f"\nLa baseline a {base['Accuracy']:.0%} d'accuracy mais un rappel de {base['Recall']:.0%} : elle ne détecte aucun abandon.")
print("On compare donc surtout le F1 et le rappel de la classe « abandon », ainsi que l'AUC.")

# %% [6] Matrice de confusion du meilleur modèle (F1)
best = results.sort_values("F1", ascending=False).iloc[0]["modèle"]
fig, ax = plt.subplots(figsize=(4.6, 4.2))
ConfusionMatrixDisplay.from_estimator(MODELS[best], X_test, y_test, display_labels=["tient", "abandonne"],
                                      cmap="Blues", ax=ax, colorbar=False)
ax.set_title(f"Matrice de confusion — {best}")
plt.tight_layout(); plt.savefig(FIG_DIR / "05_confusion.png", dpi=110); plt.close()
print("Meilleur modèle (F1) :", best)
