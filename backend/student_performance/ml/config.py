"""Configuration centrale du module Academic Performance Prediction."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "dataset" / "student-mat.csv"
SAVED_MODELS_DIR = BASE_DIR / "ml" / "saved_models"
REGRESSION_DIR = SAVED_MODELS_DIR / "regression"
CLASSIFICATION_DIR = SAVED_MODELS_DIR / "classification"

CSV_SEPARATOR = ";"
TARGET = "G3"
PASS_THRESHOLD = 10          # G3 >= 10 -> Pass (1), sinon Fail (0)
# Séparation : train_test_split(test_size=0.33, random_state=0)
TEST_SIZE = 0.33
SPLIT_RANDOM_STATE = 0
RANDOM_STATE = 42            # graine des modèles (arbres, forêts, SGD...)

# --- Variables explicatives (toutes existent dans student-mat.csv, G3 exclu) ---
SIMPLE_FEATURES = ["G2"]
MULTIPLE_FEATURES = ["G1", "G2", "studytime", "absences", "freetime", "famsup", "activities"]
ADVANCED_FEATURES = [
    "G1", "G2", "studytime", "failures", "absences", "freetime", "goout", "health",
    "age", "Medu", "Fedu", "famsup", "schoolsup", "activities", "higher",
    "internet", "sex", "school",
]

# Variables catégorielles (le reste est numérique/ordinal, traité comme numérique)
CATEGORICAL_COLUMNS = {
    "school", "sex", "address", "famsize", "Pstatus", "Mjob", "Fjob", "reason",
    "guardian", "schoolsup", "famsup", "paid", "activities", "nursery",
    "higher", "internet", "romantic",
}

# Modèle -> (jeu de variables, nom lisible). Algorithmes vus en cours/TP.
REGRESSION_MODELS = {
    "linear_simple": ("simple", "Linear Regression (simple)"),
    "linear_multiple": ("multiple", "Linear Regression (multiple)"),
    "sgd": ("advanced", "Gradient Descent (SGDRegressor)"),
    "svr_linear": ("advanced", "SVR (kernel linear)"),
    "svr_rbf": ("advanced", "SVR (kernel rbf)"),
    "decision_tree": ("advanced", "Decision Tree Regressor"),
    "random_forest": ("advanced", "Random Forest Regressor"),
    "bagging": ("advanced", "Bagging Regressor"),
    "xgboost": ("advanced", "XGBoost Regressor"),
    "knn": ("advanced", "KNN Regressor"),
}
CLASSIFICATION_MODELS = {
    "logistic_regression": "Logistic Regression",
    "sgd": "Gradient Descent (SGDClassifier)",
    "svc_linear": "SVC (kernel linear)",
    "svc_rbf": "SVC (kernel rbf)",
    "svc_sigmoid": "SVC (kernel sigmoid)",
    "decision_tree": "Decision Tree Classifier",
    "random_forest": "Random Forest Classifier",
    "bagging": "Bagging Classifier",
    "xgboost": "XGBoost Classifier",
    "knn": "K-Nearest Neighbors",
}
FEATURE_SETS = {"simple": SIMPLE_FEATURES, "multiple": MULTIPLE_FEATURES, "advanced": ADVANCED_FEATURES}

# --- Méthode Holdout classique ---
# 1) Split Train/Test  2) tous les modèles sont entraînés sur Train  3) prédictions sur Test
# 4) MAE, MSE, RMSE, R²  5) comparaison  6) le meilleur modèle (sur le Test) est sauvegardé.
BEST_MODEL_FILE = "best_model.joblib"
SELECTION = {
    "regression": {"metric": "rmse", "lower_is_better": True, "label": "RMSE sur le jeu de test"},
    "classification": {"metric": "f1", "lower_is_better": False, "label": "F1-score sur le jeu de test"},
}
