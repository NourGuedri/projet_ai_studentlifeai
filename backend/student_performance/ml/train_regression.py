"""Entraînement et comparaison des modèles de régression (cible : G3) - méthode Holdout.

Algorithmes vus en cours : Linear Regression (simple/multiple), Gradient Descent (SGD), SVR,
Decision Tree, Random Forest, Bagging, XGBoost, KNN.

Usage (depuis backend/) :  python -m student_performance.ml.train_regression
"""
import json

import joblib
from sklearn.ensemble import BaggingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, SGDRegressor
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

from . import config
from .evaluate import regression_metrics
from .preprocessing import build_preprocessor, feature_metadata, load_dataset, make_xy, missing_values_report
from .selection import print_ranking, select_best, selection_summary

RS = config.RANDOM_STATE


def _estimator(key):
    return {
        "linear_simple": LinearRegression(),
        "linear_multiple": LinearRegression(),
        # Descente de gradient stochastique (nécessite des variables standardisées)
        "sgd": SGDRegressor(max_iter=5000, tol=1e-4, learning_rate="adaptive", eta0=0.01, random_state=RS),
        "svr_linear": SVR(kernel="linear", C=1.0),
        "svr_rbf": SVR(kernel="rbf", C=10.0, gamma="scale"),
        "decision_tree": DecisionTreeRegressor(max_depth=4, random_state=RS),
        "random_forest": RandomForestRegressor(n_estimators=200, random_state=RS, n_jobs=-1),
        "bagging": BaggingRegressor(n_estimators=100, random_state=RS, n_jobs=-1),  # base : arbre de décision
        "xgboost": XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=RS),
        "knn": KNeighborsRegressor(n_neighbors=7),
    }[key]


# Modèles sensibles à l'échelle des variables -> StandardScaler dans le pipeline
_SCALED = {"linear_simple", "linear_multiple", "sgd", "svr_linear", "svr_rbf", "knn"}


def train(data_path=None, output_dir=None) -> dict:
    output_dir = output_dir or config.REGRESSION_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    df = load_dataset(data_path)
    results, fitted = {}, {}
    split = {}

    for key, (fset, label) in config.REGRESSION_MODELS.items():
        features = config.FEATURE_SETS[fset]
        X, y, _ = make_xy(df, features)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=config.TEST_SIZE, random_state=config.SPLIT_RANDOM_STATE
        )
        split = {"test_size": config.TEST_SIZE, "random_state": config.SPLIT_RANDOM_STATE,
                 "n_train": int(len(X_train)), "n_test": int(len(X_test))}
        pipe = Pipeline([
            ("preprocess", build_preprocessor(features, scale=key in _SCALED)),
            ("model", _estimator(key)),
        ])
        pipe.fit(X_train, y_train)   # 2) entraînement sur Train
        y_pred = pipe.predict(X_test)  # 3) prédictions sur Test
        results[key] = {
            "name": label,
            "features": features,
            "test": regression_metrics(y_test, y_pred),  # 4) MAE, MSE, RMSE, R² (+ variance expliquée)
            "test_predictions": {  # vraies valeurs vs prédites, pour le graphique
                "y_true": [float(v) for v in y_test],
                "y_pred": [float(v) for v in y_pred],
            },
        }
        fitted[key] = pipe  # gardé en mémoire ; seul le meilleur sera sauvegardé

    # 5) Comparaison des résultats sur Test, puis sauvegarde du meilleur modèle uniquement
    best_key = select_best(results, "regression")
    print_ranking(results, best_key, "regression")
    selected = selection_summary(results, best_key, "regression")
    joblib.dump(
        {"task": "regression", "key": best_key, "name": results[best_key]["name"],
         "features": results[best_key]["features"], "pipeline": fitted[best_key]},
        output_dir / config.BEST_MODEL_FILE,
    )

    payload = {
        "selected": selected,
        "split": split,
        "n_samples": int(len(df)),
        "missing_values": missing_values_report(df),
        "feature_metadata": feature_metadata(df, config.ADVANCED_FEATURES),
        "models": results,
    }
    (output_dir / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    train()
