"""Chargement du dataset et construction du prétraitement (sans fuite de données)."""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import config


def load_dataset(path=None) -> pd.DataFrame:
    """Lire le dataset."""
    path = path or config.DATASET_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset introuvable : {path}. Placez student-mat.csv dans student_performance/dataset/."
        )
    return pd.read_csv(path, sep=config.CSV_SEPARATOR)


def missing_values_report(df: pd.DataFrame) -> dict:
    return {c: int(n) for c, n in df.isna().sum().items() if n > 0} #les valeurs manquantes 


def split_columns(features: list[str]) -> tuple[list[str], list[str]]:
    categorical = [c for c in features if c in config.CATEGORICAL_COLUMNS]
    numeric = [c for c in features if c not in config.CATEGORICAL_COLUMNS]
    return numeric, categorical


def build_preprocessor(features: list[str], scale: bool) -> ColumnTransformer:
    """Imputation + (StandardScaler si scale) pour le numérique ; OneHotEncoder pour le catégoriel.

    Le préprocesseur est ajusté uniquement sur le train (à l'intérieur du Pipeline),
    donc sans fuite d'information du jeu de test (pas de data leakage).
    """
    numeric, categorical = split_columns(features)
    num_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        num_steps.append(("scaler", StandardScaler()))
    transformers = []
    if numeric:
        transformers.append(("num", Pipeline(num_steps), numeric))
    if categorical:
        transformers.append((
            "cat",
            Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]),
            categorical,
        ))
    return ColumnTransformer(transformers)


def make_xy(df: pd.DataFrame, features: list[str]):
    """X sans G3 ; y_regression = G3 ; y_classification calculé en mémoire (pas de colonne Pass_Fail)."""
    if config.TARGET in features:
        raise ValueError("G3 ne doit jamais être dans les variables explicatives.")
    missing = [f for f in features if f not in df.columns]
    if missing:
        raise ValueError(f"Colonnes absentes du dataset : {missing}")
    X = df[features]
    y_regression = df[config.TARGET]
    y_classification = (df[config.TARGET] >= config.PASS_THRESHOLD).astype(int)
    return X, y_regression, y_classification


def feature_metadata(df: pd.DataFrame, features: list[str]) -> list[dict]:
    """Description des champs (utile aux formulaires frontend), calculée sur les vraies données."""
    meta = []
    for f in features:
        if f in config.CATEGORICAL_COLUMNS:
            meta.append({"name": f, "type": "categorical", "choices": sorted(df[f].dropna().unique().tolist())})
        else:
            meta.append({"name": f, "type": "numeric", "min": int(df[f].min()), "max": int(df[f].max())})
    return meta
