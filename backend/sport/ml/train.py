# train.py — Entraînement final des modèles choisis à l'étape 6 + sauvegarde (joblib)
# A : meilleur modèle de régression (adhérence en %)      -> models/adherence_regressor.joblib
# B : meilleur classifieur (risque d'abandon), seuil optimisé -> models/dropout_classifier.joblib
# Les noms des modèles viennent de models/evaluation.json (aucun choix « à la main »).

# %% [1] Imports et chemins
from datetime import date
from pathlib import Path
import json
import joblib
import pandas as pd
import sklearn
import xgboost

from sport_common import FEATURES, TARGET_REG, TARGET_CLF, CAT, GOALS, LEVELS, EQUIPMENT, DROPOUT_BELOW
from sport_zoo import regression_models, classification_models

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
DATA_DIR, MODELS_DIR = BASE / "dataset", BASE / "models"
MODELS_DIR.mkdir(exist_ok=True)

# %% [2] Données + résultats de l'évaluation (étape 6)
data = pd.read_csv(DATA_DIR / "sport_features.csv")
X = data[FEATURES]
with open(MODELS_DIR / "evaluation.json", encoding="utf-8") as f:
    evaluation = json.load(f)
best_reg, best_clf = evaluation["best_regression"], evaluation["best_classification"]
reg_eval = next(r for r in evaluation["regression_kfold"] if r["modèle"] == best_reg)
clf_eval = next(r for r in evaluation["classification_kfold"] if r["modèle"] == best_clf)
thr_eval = next(r for r in evaluation["thresholds"] if r["seuil"] == "optimisé")
THRESHOLD = thr_eval["valeur"]
print("Régression :", best_reg, "| Classification :", best_clf, "| seuil :", THRESHOLD)

# %% [3] Entraînement sur TOUTES les données (le test a déjà servi à l'évaluation)
regressor = regression_models()[best_reg].fit(X, data[TARGET_REG])
joblib.dump(regressor, MODELS_DIR / "adherence_regressor.joblib")
pos_weight = (data[TARGET_CLF] == 0).sum() / (data[TARGET_CLF] == 1).sum()
classifier = classification_models(pos_weight)[best_clf].fit(X, data[TARGET_CLF])
joblib.dump(classifier, MODELS_DIR / "dropout_classifier.joblib")
print("Modèles enregistrés.")

# %% [4] Fiche des modèles (lue par Django et affichée sur la page Sport)
metrics = {
    "trained_on": date.today().isoformat(),
    "dataset": "Jeu synthétique (4 000 profils d'étudiants, règles inspirées des recommandations OMS) — "
               "voir 01_donnees.py",
    "n_rows": int(len(data)),
    "features": FEATURES,
    "dropout_below_pct": DROPOUT_BELOW,
    "decision_threshold": THRESHOLD,
    "regression": {"model": best_reg, "kfold_5": reg_eval},
    "classification": {"model": best_clf, "kfold_5": clf_eval, "test_with_threshold": thr_eval},
    "importance": evaluation["importance"],
    "categories": {"goal": GOALS, "level": LEVELS, "equipment": EQUIPMENT},
    "versions": {"scikit-learn": sklearn.__version__, "xgboost": xgboost.__version__},
}
with open(MODELS_DIR / "metrics.json", "w", encoding="utf-8") as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)
print("Fiche enregistrée : metrics.json")

# %% [5] Vérification : rechargement + 3 prédictions
from sport_predict import predict_plan  # noqa: E402

for example in [
    dict(goal="perte_poids", level="debutant", equipment="aucun", age=21, study_hours_week=25, sleep_hours=7.5,
         free_minutes_day=60, sessions_per_week=3, minutes_per_session=35, intensity=2),
    dict(goal="force", level="debutant", equipment="aucun", age=22, study_hours_week=45, sleep_hours=5.5,
         free_minutes_day=30, sessions_per_week=5, minutes_per_session=75, intensity=5),
    dict(goal="endurance", level="avance", equipment="salle", age=24, study_hours_week=20, sleep_hours=8,
         free_minutes_day=90, sessions_per_week=4, minutes_per_session=60, intensity=4),
]:
    print(predict_plan(example))
