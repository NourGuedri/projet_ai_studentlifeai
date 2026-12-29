"""Moteur de recommandation de tenue : style (filtre) + météo (couches, chaussures) + harmonie des couleurs.

Volontairement simple et explicable (règles métier, pas de ML). Résultat reproductible avec `seed`.

Le STYLE demandé est un filtre : en « Sport » on ne propose jamais un pantalon classique, en « Formel » jamais un
jogging ou des baskets. S'il manque une pièce de ce style, on le DIT (et on propose ce qu'il faudrait ajouter) au lieu
de la remplacer en silence. `strict=False` rétablit l'ancien comportement (le style n'est alors qu'une préférence).
"""
import random

from .ml.labels import (JACKET_TYPES, KNIT_TYPES, LIGHT_BOTTOMS, NEUTRAL_COLORS, OPEN_SHOES,
                        STYLE_BLOCKED_TYPES, STYLE_COMPATIBLE)

RAIN_LIKELY = 60        # % de probabilité de pluie dans la journée : on prévoit une protection
RAIN_POSSIBLE = 30      # % à partir duquel on conseille un parapluie
TEMP_SWING = 6          # écart (°C) avec le minimum/maximum du jour qui mérite un conseil

CATEGORY_LABELS = {"Haut": "haut", "Bas": "bas", "Chaussures": "paire de chaussures", "Couche": "veste ou pull", "Robe": "robe"}
SUGGESTIONS = {
    ("Haut", "Sport"): "un t-shirt ou un sweat", ("Haut", "Formel"): "une chemise ou un top élégant",
    ("Bas", "Sport"): "un jogging ou un short", ("Bas", "Formel"): "un pantalon ou une jupe",
    ("Chaussures", "Sport"): "des baskets", ("Chaussures", "Formel"): "des chaussures de ville, des ballerines ou des talons",
    ("Couche", "Sport"): "une veste ou un sweat", ("Couche", "Formel"): "une veste ou un pull",
}


def _temperature_band(feels_like):
    if feels_like < 12:
        return "cold"
    if feels_like < 18:
        return "cool"
    if feels_like < 24:
        return "mild"
    return "hot"


def style_compatible(item, style):
    """Un vêtement convient-il au style demandé ?
    Son style enregistré prime ; sinon il doit être compatible et son type ne doit pas être incongru
    (ex. un pantalon classique pour du sport, un jogging pour un style formel)."""
    if item.style == style:
        return True
    if item.style not in STYLE_COMPATIBLE[style]:
        return False
    return item.item_type not in STYLE_BLOCKED_TYPES[style]


def recommend(items, weather, style=None, seed=None, strict=True):
    rng = random.Random(seed)
    band = _temperature_band(weather["feels_like"])
    rain_probability = weather.get("rain_probability") or 0
    raining_now = bool(weather["rain"])
    rain = raining_now or rain_probability >= RAIN_LIKELY
    strict_style = bool(style) and strict
    advice, missing, chosen = [], [], []

    by_cat = {}
    for item in items:
        by_cat.setdefault(item.category, []).append(item)

    def pick(candidates):
        """Meilleur candidat : style demandé + couleur qui s'accorde avec ce qui est déjà choisi."""
        if not candidates:
            return None
        colored = {c.color for c in chosen if c.color not in NEUTRAL_COLORS}

        def score(it):
            s = rng.random()
            if style and it.style == style:
                s += 1.5
            if it.color in NEUTRAL_COLORS:
                s += 1
            elif not colored or it.color in colored:
                s += 0.5          # une seule couleur vive à la fois
            else:
                s -= 1
            return s
        best = max(candidates, key=score)
        chosen.append(best)
        return best

    def pool(category, exclude_types=(), only_types=None):
        found = [i for i in by_cat.get(category, [])
                 if i.item_type not in exclude_types and (only_types is None or i.item_type in only_types)]
        return [i for i in found if style_compatible(i, style)] if strict_style else found

    # --- base : robe, ou haut + bas
    dresses = pool("Robe")
    # robe : par temps doux ou chaud, ou par temps frais si une veste peut l'accompagner
    dress_weather = band in ("mild", "hot") or (band == "cool" and bool(pool("Couche", only_types=JACKET_TYPES)))
    use_dress = bool(dresses) and dress_weather and not rain and rng.random() < 0.4
    if use_dress:
        pick(dresses)
    else:
        pick(pool("Haut"))
        bottoms = pool("Bas", exclude_types=LIGHT_BOTTOMS if band in ("cold", "cool") else ())
        if not bottoms and band in ("cold", "cool") and pool("Bas"):
            bottoms = pool("Bas")
            advice.append("Il fait frais : prévoyez des collants ou un vêtement chaud avec ce bas léger.")
        pick(bottoms)

    # --- couches selon la température et la pluie
    knits, jackets = pool("Couche", only_types=KNIT_TYPES), pool("Couche", only_types=JACKET_TYPES)
    need = {"cold": 2, "cool": 1, "mild": 1 if rain else 0, "hot": 1 if rain else 0}[band]
    placed = 0
    if band == "cold":
        placed += pick(knits) is not None      # pull d'abord, veste par-dessus
        placed += pick(jackets) is not None
    elif band == "cool":
        placed += pick(jackets if use_dress or (rain and jackets) else knits + jackets) is not None
    elif rain:
        placed += pick(jackets or knits) is not None      # secours : une veste mal reconnue passe pour un pull
    if rain and not any(i.item_type in JACKET_TYPES for i in chosen) and any(i.item_type in KNIT_TYPES for i in chosen):
        advice.append("Aucune veste dans votre dressing : un pull ou un sweat est proposé, mais il protège mal de la "
                      "pluie. Vérifiez aussi que vos vestes sont bien enregistrées comme « Veste ».")

    # --- un seul haut : un pull ou un sweat REMPLACE le haut (sauf superposition par temps froid)
    top = next((c for c in chosen if c.category == "Haut"), None)
    knit = next((c for c in chosen if c.item_type in KNIT_TYPES), None)
    top_replaced = bool(top and knit) and (band != "cold" or (knit.item_type == "Sweat" and top.item_type == "Chemise"))
    if top_replaced:
        chosen.remove(top)

    # --- chaussures
    avoid_open = rain or band in ("cold", "cool")
    shoes = pool("Chaussures", exclude_types=OPEN_SHOES if avoid_open else ())
    if not shoes and pool("Chaussures"):
        shoes = pool("Chaussures")
        advice.append("Vos chaussures ouvertes ne sont pas idéales par ce temps.")
    pick(shoes)

    # --- pièces manquantes : par catégorie, avec le style en cause quand c'est lui qui bloque
    chosen_categories = {c.category for c in chosen}
    if top_replaced:
        chosen_categories.add("Haut")          # le pull / sweat tient lieu de haut
    needed = (["Robe"] if use_dress else ["Haut", "Bas"]) + ["Chaussures"] + (["Couche"] if need else [])
    style_gaps = []
    for category in needed:
        complete = placed >= need if category == "Couche" else category in chosen_categories
        if complete:
            continue
        if strict_style and by_cat.get(category):
            style_gaps.append(category)
            suggestion = SUGGESTIONS.get((category, style), "une pièce adaptée")
            missing.append(f"Aucun {CATEGORY_LABELS[category]} de style {style} dans votre dressing : "
                           f"ajoutez {suggestion}, ou autorisez les autres styles.")
        elif category == "Couche":
            missing.append("Aucune veste ou aucun pull adapté dans votre dressing : "
                           "ajoutez-en un pour les jours de froid ou de pluie.")
        else:
            label = {"Robe": "une robe", "Haut": "un haut", "Bas": "un bas", "Chaussures": "des chaussures"}[category]
            missing.append(f"Ajoutez {label} à votre dressing pour obtenir une tenue complète.")

    # --- conseils météo
    if raining_now:
        advice.append("Il pleut : pensez au parapluie.")
    elif rain_probability >= RAIN_LIKELY:
        advice.append(f"Pluie probable aujourd'hui ({rain_probability} %) : prévoyez une veste et un parapluie.")
    elif rain_probability >= RAIN_POSSIBLE:
        advice.append(f"Risque d'averses ({rain_probability} %) : un parapluie peut servir.")
    if band == "hot":
        advice.append("Il fait chaud : privilégiez des vêtements légers et pensez à vous hydrater.")
    if band == "cold":
        advice.append("Il fait froid : superposez les couches.")
    tmin, tmax = weather.get("temp_min"), weather.get("temp_max")
    if tmin is not None and tmin <= weather["feels_like"] - TEMP_SWING:
        advice.append(f"Le minimum du jour est de {tmin}°C : gardez une veste avec vous pour le matin ou le soir.")
    if tmax is not None and tmax >= weather["feels_like"] + TEMP_SWING:
        advice.append(f"La température montera jusqu'à {tmax}°C : choisissez des couches faciles à retirer.")
    if style and not strict:
        advice.append(f"Style {style} non imposé : des pièces d'autres styles peuvent apparaître.")

    return {"items": chosen, "advice": advice, "missing": list(dict.fromkeys(missing)), "style_gaps": style_gaps,
            "rain_expected": rain}