"""Entraînement et comparaison des modèles de classification (Pass/Fail) - méthode Holdout.

La cible est calculée en mémoire : (G3 >= 10).astype(int). Aucun CSV n'est modifié.
Algorithmes vus en cours : Logistic Regression, Gradient Descent (SGD), SVC (linear/rbf/sigmoid),
Decision Tree, Random Forest, Bagging, XGBoost, KNN.

Usage (depuis backend/) :  python -m student_performance.ml.train_classification
"""
import json

import joblib
from sklearn.ensemble import BaggingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from . import config
from .evaluate import classification_metrics
from .preprocessing import build_preprocessor, feature_metadata, load_dataset, make_xy, missing_values_report
from .selection import print_ranking, select_best, selection_summary

RS = config.RANDOM_STATE


def _estimator(key):
    return {
        "logistic_regression": LogisticRegression(max_iter=1000),
        # Descente de gradient stochastique avec perte logistique (donne aussi des probabilités)
        "sgd": SGDClassifier(loss="log_loss", max_iter=5000, tol=1e-4, random_state=RS),
        # Hyperparamètres 
        "svc_linear": SVC(kernel="linear", C=1, probability=True, random_state=RS),
        "svc_rbf": SVC(kernel="rbf", C=1, gamma="auto", probability=True, random_state=RS),
        "svc_sigmoid": SVC(kernel="sigmoid", coef0=1, gamma="scale", probability=True, random_state=RS),
        "decision_tree": DecisionTreeClassifier(criterion="gini", max_depth=4, random_state=RS),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=RS, n_jobs=-1),
        "bagging": BaggingClassifier(n_estimators=100, random_state=RS, n_jobs=-1),  # base : arbre de décision
        "xgboost": XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=RS,
                                 eval_metric="logloss"),
        "knn": KNeighborsClassifier(n_neighbors=7),
    }[key]


_SCALED = {"logistic_regression", "sgd", "svc_linear", "svc_rbf", "svc_sigmoid", "knn"}


def train(data_path=None, output_dir=None) -> dict:
    output_dir = output_dir or config.CLASSIFICATION_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    df = load_dataset(data_path)
    features = config.ADVANCED_FEATURES
    X, _, y = make_xy(df, features) #make du preprocessing pour avoir X et y (y = Pass/Fail) et _ pour cible de regression (G3) qui n'est pas utilisée ici

    #  on vérifie si le dataset est équilibré )
    counts = y.value_counts()
    minority_share = float(counts.min() / counts.sum()) # % de class min
    print(f"Répartition : Pass={int(counts.get(1, 0))}, Fail={int(counts.get(0, 0))} "
          f"(classe minoritaire : {minority_share:.0%})")

    # stratify : conserve la proportion Pass/Fail dans train et test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.TEST_SIZE, random_state=config.SPLIT_RANDOM_STATE, stratify=y
    ) #test_size = 0.33 donc 33% du dataset pour test et 67% pour train et random_state = 0 pour reproductibilité 
    #Il permet de conserver approximativement la même proportion de Pass et Fail dans Train et Test.
    results, fitted = {}, {} #dic pour stocker results

    for key, label in config.CLASSIFICATION_MODELS.items():
        pipe = Pipeline([
            ("preprocess", build_preprocessor(features, scale=key in _SCALED)),
            ("model", _estimator(key)),
        ])
        pipe.fit(X_train, y_train)     # entraînement sur Train
        y_pred = pipe.predict(X_test)  # prédictions sur Test
        results[key] = {
            "name": label,
            "features": features,
            "test": classification_metrics(y_test, y_pred),
        }
        fitted[key] = pipe  # gardé en mémoire ; seul le meilleur sera sauvegardé

    # Comparaison des résultats sur Test, puis sauvegarde du meilleur modèle uniquement
    best_key = select_best(results, "classification")
    print_ranking(results, best_key, "classification")
    selected = selection_summary(results, best_key, "classification")
    joblib.dump(
        {"task": "classification", "key": best_key, "name": results[best_key]["name"],
         "features": results[best_key]["features"], "pipeline": fitted[best_key]},
        output_dir / config.BEST_MODEL_FILE,
    )

    payload = { #dictionnaire qui regroupe les informations nécessaires au frontend et au suivi des résultats.
        "selected": selected,
        "split": {"test_size": config.TEST_SIZE, "random_state": config.SPLIT_RANDOM_STATE,
                  "n_train": int(len(X_train)), "n_test": int(len(X_test))},
        "n_samples": int(len(df)), #nbr de ligne de dataset
        "missing_values": missing_values_report(df),
        "class_distribution": {"fail": int((y == 0).sum()), "pass": int((y == 1).sum()),
                               "minority_share": round(minority_share, 4), "is_balanced": minority_share >= 0.4},
        "feature_metadata": feature_metadata(df, features),#informations sur les variables explicatives
        "classes": {"0": "Fail", "1": "Pass"},
        "models": results,
    }
    (output_dir / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    train()
