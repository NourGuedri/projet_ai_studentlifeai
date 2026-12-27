# sport_gym_zoo.py — Modèles comparés sur le jeu de données de salle de sport (cours : ch. 2, 3, 4)

from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, SGDRegressor
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from xgboost import XGBClassifier, XGBRegressor

from sport_gym import CAL_CAT, CAL_NUM, LVL_CAT, LVL_NUM, make_preprocessor

# Du plus simple au plus complexe : sert à départager deux modèles quasi à égalité
CAL_ORDER = ["Régression linéaire (matrice de conception)", "Régression linéaire (descente de gradient)",
             "Arbre de décision (profondeur 5)", "Random Forest", "XGBoost"]


def _pipe(cat, num, model, scale=True):
    return Pipeline([("pre", make_preprocessor(cat, num, scale)), ("model", model)])


def calories_models():
    c, n = CAL_CAT, CAL_NUM
    return {
        "Baseline (moyenne)": _pipe(c, n, DummyRegressor()),
        "Régression linéaire (matrice de conception)": _pipe(c, n, LinearRegression()),
        "Régression linéaire (descente de gradient)": _pipe(c, n, SGDRegressor(
            learning_rate="constant", eta0=0.01, max_iter=2000, tol=1e-4, random_state=42)),
        "Arbre de décision (profondeur 5)": _pipe(c, n, DecisionTreeRegressor(max_depth=5, random_state=42), False),
        "Random Forest": _pipe(c, n, RandomForestRegressor(n_estimators=200, max_depth=8, min_samples_leaf=3,
                                                            random_state=42, n_jobs=-1), False),
        "XGBoost": _pipe(c, n, XGBRegressor(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8,
                                            random_state=42), False),
    }


def _svm(**kw):
    """SVM + calibration : transforme le score du SVM en probabilités."""
    return CalibratedClassifierCV(SVC(random_state=42, **kw), ensemble=False, cv=3)


def level_models():
    """Classification à 3 classes (1 = débutant, 2 = intermédiaire, 3 = avancé). XGBoost veut des classes 0..2."""
    c, n = LVL_CAT, LVL_NUM
    return {
        "Baseline (classe majoritaire)": _pipe(c, n, DummyClassifier(strategy="most_frequent")),
        "Régression logistique (multinomiale)": _pipe(c, n, LogisticRegression(max_iter=2000)),
        "SVM noyau linéaire": _pipe(c, n, _svm(kernel="linear", C=1.0)),
        "SVM noyau polynomial": _pipe(c, n, _svm(kernel="poly", degree=3, C=1.0)),
        "SVM noyau RBF": _pipe(c, n, _svm(kernel="rbf", C=3.0, gamma="scale")),
        "Arbre de décision (profondeur 4)": _pipe(c, n, DecisionTreeClassifier(max_depth=4, random_state=42), False),
        "Random Forest": _pipe(c, n, RandomForestClassifier(n_estimators=300, max_depth=6, min_samples_leaf=3,
                                                             random_state=42, n_jobs=-1), False),
        "XGBoost": _pipe(c, n, XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8,
                                             eval_metric="mlogloss", random_state=42), False),
    }
