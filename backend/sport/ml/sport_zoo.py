# sport_zoo.py — Les modèles comparés (cours : chapitres II, III et IV), définis une seule fois.
# Utilisé par 04_regression.py, 05_classification.py, 06_evaluation.py et train.py,
# pour que l'évaluation et l'entraînement final parlent exactement des mêmes modèles.

from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, SGDRegressor
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from xgboost import XGBClassifier, XGBRegressor

from sport_common import make_preprocessor


def pipe(model, scale=True):
    """Prétraitement (one-hot + mise à l'échelle si besoin) + modèle, dans un seul objet."""
    return Pipeline([("pre", make_preprocessor(scale=scale)), ("model", model)])


def svm(**kw):
    """SVM + calibration : transforme le score du SVM en probabilité (nécessaire pour choisir un seuil)."""
    return CalibratedClassifierCV(SVC(class_weight="balanced", random_state=42, **kw), ensemble=False, cv=3)


def regression_models():
    # Les arbres n'ont pas besoin de mise à l'échelle ; les modèles linéaires, si.
    return {
        "Baseline (moyenne)": pipe(DummyRegressor(strategy="mean")),
        "Régression linéaire (matrice de conception)": pipe(LinearRegression()),
        "Régression linéaire (descente de gradient)": pipe(
            SGDRegressor(learning_rate="constant", eta0=0.01, max_iter=2000, tol=1e-4, random_state=42)),
        "Arbre de décision (profondeur max)": pipe(DecisionTreeRegressor(random_state=42), False),
        "Arbre de décision (profondeur 6)": pipe(DecisionTreeRegressor(max_depth=6, random_state=42), False),
        "Random Forest": pipe(RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=3,
                                                    random_state=42, n_jobs=-1), False),
        "XGBoost": pipe(XGBRegressor(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8,
                                     random_state=42), False),
    }


def classification_models(pos_weight=1.0):
    # Classes déséquilibrées (≈ 24 % d'abandons) : class_weight="balanced" / scale_pos_weight donnent
    # plus de poids à la classe rare, sinon un modèle qui répond toujours « pas d'abandon » aurait
    # déjà 76 % d'accuracy.
    return {
        "Baseline (classe majoritaire)": pipe(DummyClassifier(strategy="most_frequent")),
        "Régression logistique": pipe(LogisticRegression(max_iter=1000, class_weight="balanced")),
        "SVM noyau linéaire": pipe(svm(kernel="linear", C=1.0)),
        "SVM noyau polynomial": pipe(svm(kernel="poly", degree=3, C=1.0)),
        "SVM noyau RBF": pipe(svm(kernel="rbf", C=3.0, gamma="scale")),
        "Arbre de décision (profondeur 5)": pipe(
            DecisionTreeClassifier(max_depth=5, class_weight="balanced", random_state=42), False),
        "Random Forest": pipe(RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=3,
                                                     class_weight="balanced", random_state=42, n_jobs=-1), False),
        "XGBoost": pipe(XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8,
                                      scale_pos_weight=pos_weight, eval_metric="logloss", random_state=42), False),
    }
