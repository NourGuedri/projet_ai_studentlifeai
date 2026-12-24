"""Sélection du meilleur modèle (méthode Holdout) : comparaison des métriques sur le jeu de test."""
from . import config


def select_best(results: dict, task: str) -> str:
    """Retourne la clé du meilleur modèle selon le critère de `config.SELECTION[task]` (métrique de test)."""
    crit = config.SELECTION[task]
    pick = min if crit["lower_is_better"] else max
    return pick(results, key=lambda k: results[k]["test"][crit["metric"]])


def selection_summary(results: dict, best_key: str, task: str) -> dict:
    crit = config.SELECTION[task]
    best = results[best_key]
    return {
        "key": best_key,
        "name": best["name"],
        "metric": crit["metric"],
        "criterion_label": crit["label"],
        "score": best["test"][crit["metric"]],
        "features": best["features"],
        "test": best["test"],
    }


def print_ranking(results: dict, best_key: str, task: str) -> None:
    crit = config.SELECTION[task]
    m = crit["metric"]
    print(f"\n{'Modèle':<34}{m.upper():>10}")
    for k, r in sorted(results.items(), key=lambda kv: kv[1]["test"][m], reverse=not crit["lower_is_better"]):
        print(f"{r['name']:<34}{r['test'][m]:>10.4f}{'   <-- sélectionné' if k == best_key else ''}")
    print(f"Modèle sélectionné : {results[best_key]['name']}\n")
