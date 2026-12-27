# train_gym.py — Entraînement final des 2 modèles « données réelles » + sauvegarde (joblib)
# Les noms des modèles viennent de models/gym_*_evaluation.json (scripts 09 et 10).

# %% [1] Imports
from datetime import date
from pathlib import Path
import json
import joblib
import sklearn

from sport_gym import load_gym, CAL_FEATURES, LVL_FEATURES, LEVEL_NAMES
from sport_gym_zoo import calories_models, level_models

try:
    BASE = Path(__file__).resolve().parent
except NameError:
    BASE = Path.cwd()
MODELS_DIR = BASE / "models"

# %% [2] Entraînement sur TOUTES les données (le test a déjà servi à l'évaluation)
df = load_gym()
cal_eval = json.load(open(MODELS_DIR / "gym_calories_evaluation.json", encoding="utf-8"))
lvl_eval = json.load(open(MODELS_DIR / "gym_level_evaluation.json", encoding="utf-8"))

calories = calories_models()[cal_eval["best"]].fit(df[CAL_FEATURES], df["calories"])
joblib.dump(calories, MODELS_DIR / "gym_calories.joblib")
level = level_models()[lvl_eval["best"]].fit(df[LVL_FEATURES], df["experience"] - 1)
joblib.dump(level, MODELS_DIR / "gym_level.joblib")

# %% [3] Fiche des modèles (lue par Django)
cal_cv = next(r for r in cal_eval["kfold"] if r["modèle"] == cal_eval["best"])
lvl_cv = next(r for r in lvl_eval["kfold"] if r["modèle"] == lvl_eval["best"])
metrics = {
    "trained_on": date.today().isoformat(),
    "dataset": "Gym Members Exercise Dataset (Kaggle), 973 adhérents adultes de 18 à 59 ans",
    "n_rows": int(len(df)),
    "calories": {"model": cal_eval["best"], "features": CAL_FEATURES, "kfold_5": cal_cv,
                 "range_minutes": [float(df["minutes"].min()), float(df["minutes"].max())]},
    "level": {"model": lvl_eval["best"], "features": LVL_FEATURES, "kfold_5": lvl_cv,
              "classes": [LEVEL_NAMES[i] for i in (1, 2, 3)]},
    "versions": {"scikit-learn": sklearn.__version__},
}
json.dump(metrics, open(MODELS_DIR / "gym_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("Modèles enregistrés :", cal_eval["best"], "|", lvl_eval["best"])

# %% [4] Vérification : rechargement + exemples
from sport_predict import predict_calories, suggest_level  # noqa: E402

print(predict_calories("Female", 22, 60, 1.65, 45, "debutant", 3), "kcal pour 45 min (débutante)")
print(predict_calories("Male", 22, 75, 1.78, 20, "intermediaire", 3), "kcal pour 20 min")
print(suggest_level("Female", 22, 60, 1.65, 2, 30))
print(suggest_level("Male", 24, 80, 1.80, 5, 100))
