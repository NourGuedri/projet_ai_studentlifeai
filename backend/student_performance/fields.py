"""Description et validation des champs de formulaire (vraies colonnes de student-mat.csv).

Intervalles et libellés issus de la documentation officielle du dataset UCI.
"""
from .ml import predict

_YN = ["no", "yes"]
_LEVEL5 = {"1": "très faible", "2": "faible", "3": "moyen", "4": "élevé", "5": "très élevé"}

FIELD_SPECS = {
    "G1": {"label": "Note du 1er trimestre (sur 20)", "type": "numeric", "min": 0, "max": 20},
    "G2": {"label": "Note du 2e trimestre (sur 20)", "type": "numeric", "min": 0, "max": 20},
    "studytime": {"label": "Temps d'étude hebdomadaire", "type": "numeric", "min": 1, "max": 4,
                  "options": {"1": "< 2 h", "2": "2 à 5 h", "3": "5 à 10 h", "4": "> 10 h"}},
    "failures": {"label": "Nombre d'échecs antérieurs", "type": "numeric", "min": 0, "max": 4},
    "absences": {"label": "Nombre d'absences", "type": "numeric", "min": 0, "max": 93},
    "freetime": {"label": "Temps libre après l'école", "type": "numeric", "min": 1, "max": 5, "options": _LEVEL5},
    "goout": {"label": "Sorties avec des amis", "type": "numeric", "min": 1, "max": 5, "options": _LEVEL5},
    "health": {"label": "État de santé", "type": "numeric", "min": 1, "max": 5,
               "options": {"1": "très mauvais", "2": "mauvais", "3": "moyen", "4": "bon", "5": "très bon"}},
    "age": {"label": "Âge", "type": "numeric", "min": 15, "max": 22},
    "Medu": {"label": "Niveau d'études de la mère", "type": "numeric", "min": 0, "max": 4,
             "options": {"0": "aucun", "1": "primaire", "2": "collège", "3": "lycée", "4": "supérieur"}},
    "Fedu": {"label": "Niveau d'études du père", "type": "numeric", "min": 0, "max": 4,
             "options": {"0": "aucun", "1": "primaire", "2": "collège", "3": "lycée", "4": "supérieur"}},
    "famsup": {"label": "Soutien éducatif familial", "type": "categorical", "choices": _YN},
    "schoolsup": {"label": "Soutien éducatif de l'école", "type": "categorical", "choices": _YN},
    "activities": {"label": "Activités extrascolaires", "type": "categorical", "choices": _YN},
    "higher": {"label": "Souhaite faire des études supérieures", "type": "categorical", "choices": _YN},
    "internet": {"label": "Accès à Internet à la maison", "type": "categorical", "choices": _YN},
    "sex": {"label": "Sexe", "type": "categorical", "choices": ["F", "M"]},
    "school": {"label": "École", "type": "categorical", "choices": ["GP", "MS"]},
}


def field_specs(features):
    """Liste ordonnée des champs d'un modèle, prête à être utilisée par le frontend."""
    return [{"name": f, **FIELD_SPECS[f]} for f in features]


def features_for(task: str):
    """Variables du modèle actuellement sélectionné (lève ModelNotTrainedError s'il n'existe pas)."""
    return predict.selected_features(task)


def validate_inputs(features, raw: dict):
    """Retourne (valeurs_nettoyées, erreurs). Les clés non utilisées par le modèle sont ignorées."""
    clean, errors = {}, {}
    for name in features:
        spec = FIELD_SPECS[name]
        if name not in raw or raw[name] in (None, ""):
            errors[name] = "Ce champ est obligatoire."
            continue
        value = raw[name]
        if spec["type"] == "categorical":
            if value not in spec["choices"]:
                errors[name] = f"Valeur invalide. Choix possibles : {', '.join(spec['choices'])}."
            else:
                clean[name] = value
            continue
        try:
            if isinstance(value, bool):
                raise ValueError
            number = float(value)
            if number != int(number):
                raise ValueError
            number = int(number)
        except (TypeError, ValueError):
            errors[name] = "Doit être un nombre entier."
            continue
        if not spec["min"] <= number <= spec["max"]:
            errors[name] = f"Doit être compris entre {spec['min']} et {spec['max']}."
        else:
            clean[name] = number
    return clean, errors
