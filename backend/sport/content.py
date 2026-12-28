"""Bibliothèque du « coach » : semaine type selon le nombre de jours, exercices détaillés, progression.

Les exercices sont des classiques de préparation physique (poids du corps, haltères, machines).
Rien ici n'est médical : l'application ne remplace pas l'avis d'un médecin (voir NOTICE).
"""

NOTICE = ("Programme général de remise en forme, sans valeur médicale. En cas de douleur, de malaise ou de "
          "maladie, arrêtez et demandez l'avis d'un médecin.")

FOCUS_TITLES = {
    "haut_du_corps": "Haut du corps",
    "bas_du_corps": "Bas du corps",
    "full_body": "Corps entier",
    "pousser": "Pousser (pectoraux, épaules, triceps)",
    "tirer": "Tirer (dos, biceps)",
    "jambes": "Jambes et fessiers",
    "gainage": "Abdos et gainage",
    "cardio_continu": "Cardio en continu",
    "cardio_fractionne": "Cardio fractionné",
    "mobilite": "Mobilité et étirements",
}
STRENGTH_FOCUS = {"haut_du_corps", "bas_du_corps", "full_body", "pousser", "tirer", "jambes", "gainage"}

# ---------------------------------------------------------------- la semaine type
# SPLITS[objectif][nombre de jours] = le programme de chaque jour de la semaine, dans l'ordre.
# Idée : on alterne les groupes musculaires et on sépare les séances dures (repos = progrès).
SPLITS = {
    "force": {
        2: ["full_body", "full_body"],
        3: ["haut_du_corps", "bas_du_corps", "full_body"],
        4: ["haut_du_corps", "bas_du_corps", "haut_du_corps", "bas_du_corps"],
        5: ["pousser", "tirer", "jambes", "haut_du_corps", "bas_du_corps"],
    },
    "perte_poids": {
        2: ["full_body", "cardio_fractionne"],
        3: ["cardio_fractionne", "full_body", "cardio_continu"],
        4: ["haut_du_corps", "cardio_fractionne", "bas_du_corps", "cardio_continu"],
        5: ["haut_du_corps", "cardio_fractionne", "bas_du_corps", "cardio_continu", "gainage"],
    },
    "endurance": {
        2: ["cardio_continu", "cardio_fractionne"],
        3: ["cardio_continu", "cardio_fractionne", "cardio_continu"],
        4: ["cardio_continu", "cardio_fractionne", "full_body", "cardio_continu"],
        5: ["cardio_continu", "cardio_fractionne", "full_body", "cardio_continu", "mobilite"],
    },
    "bien_etre": {
        2: ["full_body", "cardio_continu"],
        3: ["full_body", "cardio_continu", "mobilite"],
        4: ["full_body", "cardio_continu", "gainage", "mobilite"],
        5: ["full_body", "cardio_continu", "gainage", "cardio_continu", "mobilite"],
    },
}

REST_DAY_TIP = "Jour de repos : marchez 20 minutes ou faites quelques étirements. Le muscle progresse pendant le repos."


def week_split(goal, sessions_per_week):
    """Programme des jours d'entraînement d'une semaine (au plus 5 jours différents)."""
    table = SPLITS[goal]
    n = max(2, min(5, sessions_per_week))
    return table[n]


def split_summary(goal, sessions_per_week):
    return [FOCUS_TITLES[f] for f in week_split(goal, sessions_per_week)]


# ---------------------------------------------------------------- les exercices
def _ex(name, tip, easier="", harder="", hold=False):
    return {"name": name, "tip": tip, "easier": easier, "harder": harder, "hold": hold}


EX = {
    # --- poids du corps
    "pompes": _ex("Pompes", "Corps aligné de la tête aux talons, coudes à 45° du buste, descendez la poitrine près du sol.",
                  "Sur les genoux, ou mains sur une table", "Pieds surélevés sur une chaise"),
    "dips": _ex("Dips sur chaise", "Épaules loin des oreilles, descendez jusqu'à 90° au coude, dos proche de la chaise.",
                "Pieds près de la chaise, descente courte", "Jambes tendues, pieds surélevés"),
    "pike": _ex("Pompes en V (pike)", "Hanches hautes, formez un V inversé et descendez la tête vers le sol : ça travaille les épaules.",
                "Mains sur une chaise, descente courte", "Pieds surélevés"),
    "pompes_serrees": _ex("Pompes mains rapprochées", "Mains sous la poitrine, coudes le long du corps : cible les triceps.",
                          "Sur les genoux", "Une main sur un livre"),
    "rowing_table": _ex("Rowing inversé sous une table solide", "Allongé sous le bord d'une table robuste, tirez la poitrine vers elle, omoplates serrées.",
                        "Genoux pliés", "Pieds surélevés"),
    "superman": _ex("Superman (dos)", "Allongé sur le ventre, soulevez bras et jambes, tenez 2 secondes, sans cambrer le cou.",
                    "Seulement les bras ou seulement les jambes", "Tenir 4 secondes en haut"),
    "ytw": _ex("Y-T-W au sol", "Allongé sur le ventre, dessinez un Y, un T puis un W avec les bras, pouces vers le plafond : dos et épaules.",
               "Sans élévation, bras au sol", "Avec deux petites bouteilles d'eau"),
    "rowing_sac": _ex("Rowing avec un sac à dos chargé", "Penché à 45°, dos plat, tirez le sac vers le nombril, coudes près du corps.",
                      "Sac plus léger", "Sac plus lourd, un bras à la fois"),
    "curl_sac": _ex("Curl biceps avec sac ou bouteilles", "Coudes collés au corps, montez sans balancer le buste.",
                    "Charge plus légère", "Descente très lente (3 s)"),
    "squat": _ex("Squats", "Pieds largeur d'épaules, poids sur les talons, descendez comme pour vous asseoir, genoux dans l'axe des pieds.",
                 "Assis-debout sur une chaise", "Squat sauté ou pause 2 s en bas"),
    "fentes": _ex("Fentes alternées", "Grand pas en avant, genou arrière vers le sol, buste droit, genou avant au-dessus de la cheville.",
                  "Fentes arrière, plus faciles", "Fentes marchées ou avec charge"),
    "pont": _ex("Pont fessier", "Sur le dos, pieds près des fesses, poussez les hanches haut en serrant les fessiers 1 seconde.",
                "Amplitude réduite", "Une jambe à la fois"),
    "bulgare": _ex("Squat bulgare (pied arrière sur une chaise)", "Pied arrière posé sur une chaise, descendez à la verticale, poids sur la jambe avant.",
                   "Sans chaise, fente statique", "Avec un sac à dos chargé"),
    "chaise_mur": _ex("Chaise contre le mur", "Dos plaqué au mur, cuisses à l'horizontale, respirez calmement.", "Moins bas", "Une jambe tendue 5 s", hold=True),
    "mollets": _ex("Mollets debout sur une marche", "Montez sur la pointe des pieds, pause 1 s en haut, descendez lentement sous la marche.",
                   "Au sol", "Une jambe à la fois"),
    "mountain": _ex("Mountain climbers", "Mains sous les épaules, ramenez les genoux vers la poitrine en gardant le dos plat.",
                    "Mains surélevées, rythme lent", "Rythme rapide"),
    "planche": _ex("Planche sur les avant-bras", "Corps aligné, ventre et fessiers serrés, ne creusez pas le dos, respirez.",
                   "Sur les genoux", "Soulever une jambe", hold=True),
    "gainage_lateral": _ex("Gainage latéral (chaque côté)", "Sur un avant-bras, hanches hautes, corps en ligne droite.",
                           "Genou au sol", "Jambe du haut levée", hold=True),
    "dead_bug": _ex("Dead bug", "Sur le dos, bras et jambes en l'air ; allongez bras et jambe opposés en gardant le bas du dos collé au sol.",
                    "Seulement les jambes", "Avec une charge légère dans les mains"),
    "bird_dog": _ex("Bird dog", "À quatre pattes, tendez le bras droit et la jambe gauche, dos plat, puis changez.",
                    "Seulement la jambe", "Pause 3 s en extension"),
    "crunch_inverse": _ex("Crunch inversé", "Sur le dos, ramenez les genoux vers la poitrine en décollant le bassin sans élan.",
                          "Genoux pliés, amplitude réduite", "Jambes tendues"),
    "superman_hold": _ex("Superman maintenu", "Allongé sur le ventre, bras et jambes décollés, tenez la position en respirant.",
                         "Seulement les bras", "Bras en Y", hold=True),
    # --- haltères / élastiques
    "dev_halteres": _ex("Développé couché aux haltères (au sol ou sur banc)", "Poussez les haltères au-dessus de la poitrine, descendez lentement jusqu'à ce que les coudes touchent le sol.",
                        "Haltères plus légers", "Descente en 3 s"),
    "dev_epaules": _ex("Développé épaules aux haltères", "Debout ou assis, dos droit, poussez au-dessus de la tête sans cambrer.",
                       "Un bras à la fois, léger", "Tempo lent (3 s à la descente)"),
    "elev_lat": _ex("Élévations latérales", "Coudes légèrement fléchis, montez les bras jusqu'à la hauteur des épaules, sans élan.",
                    "Haltères très légers", "Pause 1 s en haut"),
    "triceps_ext": _ex("Extension triceps au-dessus de la tête", "Coudes près des oreilles, descendez l'haltère derrière la tête, remontez en tendant les bras.",
                       "Charge plus légère", "Un bras à la fois"),
    "ecartes_sol": _ex("Écartés au sol", "Allongé, bras ouverts, coudes légèrement fléchis, ramenez les haltères au-dessus de la poitrine.",
                       "Charge légère", "Pause 1 s en bas"),
    "rowing_1bras": _ex("Rowing un bras", "Une main et un genou sur une chaise ou un banc, dos plat, tirez le coude vers la hanche.",
                        "Charge plus légère", "Pause 1 s en haut"),
    "rowing_2bras": _ex("Rowing penché aux haltères", "Penché à 45°, dos plat, tirez les deux haltères vers le bas des côtes.",
                        "Haltères plus légers", "Descente en 3 s"),
    "curl_halteres": _ex("Curl biceps", "Coudes collés au corps, montez sans balancer le buste, descendez lentement.",
                         "Charge plus légère", "Alterné, 3 s à la descente"),
    "curl_marteau": _ex("Curl marteau", "Paumes face à face, coudes fixes : travaille biceps et avant-bras.", "Charge plus légère", "Tempo lent"),
    "oiseau": _ex("Oiseau (arrière d'épaule)", "Penché en avant, bras tendus sur les côtés, serrez les omoplates en montant.",
                  "Charge très légère", "Pause 1 s en haut"),
    "goblet": _ex("Squat goblet", "Haltère contre la poitrine, buste droit, descendez bas en gardant les talons au sol.",
                  "Sans charge", "Haltère plus lourd, pause 2 s en bas"),
    "roumain": _ex("Soulevé de terre roumain", "Jambes presque tendues, poussez les fesses en arrière, dos plat, haltères le long des jambes.",
                   "Charge plus légère", "Une jambe à la fois"),
    "fentes_charge": _ex("Fentes marchées avec haltères", "Pas long, buste droit, genou arrière frôle le sol.",
                         "Sans charge", "Charge plus lourde"),
    "hip_thrust": _ex("Hip thrust (dos sur un canapé)", "Haut du dos appuyé, haltère sur les hanches, poussez les hanches en serrant les fessiers.",
                      "Sans charge", "Une jambe à la fois"),
    "montees_banc": _ex("Montées sur banc ou chaise solide", "Posez tout le pied, poussez sur la jambe d'appui sans élan.",
                        "Marche plus basse", "Haltères en mains"),
    "mollets_charge": _ex("Mollets debout avec haltères", "Montez haut sur la pointe des pieds, pause 1 s, descendez lentement.",
                          "Sans charge", "Une jambe à la fois"),
    "russian": _ex("Rotations russes avec un haltère", "Assis, buste incliné, tournez le haltère d'un côté à l'autre en gardant le dos droit.",
                   "Pieds au sol", "Pieds décollés"),
    # --- salle de sport
    "dev_couche": _ex("Développé couché (barre ou machine)", "Omoplates serrées, pieds au sol, barre à hauteur de poitrine puis poussez ; demandez un pareur pour les charges lourdes.",
                      "Machine guidée, charge légère", "Pause 1 s sur la poitrine"),
    "dev_incline": _ex("Développé incliné aux haltères", "Banc incliné à 30°, poussez en gardant les poignets droits.",
                       "Charge plus légère", "Descente en 3 s"),
    "dev_epaules_m": _ex("Développé épaules (machine)", "Dos calé contre le dossier, poussez sans verrouiller les coudes.", "Charge plus légère", "Descente en 3 s"),
    "pec_deck": _ex("Écartés à la machine (pec deck)", "Coudes à hauteur d'épaules, rapprochez les bras en serrant les pectoraux.", "Charge plus légère", "Pause 1 s"),
    "triceps_poulie": _ex("Triceps à la poulie", "Coudes collés au corps, tendez les bras vers le bas sans bouger les épaules.", "Charge plus légère", "Tempo lent"),
    "tirage_vertical": _ex("Tirage vertical", "Tirez la barre vers le haut de la poitrine, épaules basses, sans vous balancer.", "Charge plus légère", "Pause 1 s en bas"),
    "rowing_poulie": _ex("Rowing poulie basse", "Dos droit, tirez la poignée vers le nombril, serrez les omoplates.", "Charge plus légère", "Pause 1 s"),
    "rowing_machine": _ex("Rowing à la machine (appui poitrine)", "Poitrine contre le support, tirez les coudes vers l'arrière.", "Charge plus légère", "Pause 1 s"),
    "face_pull": _ex("Face pull à la poulie", "Tirez la corde vers le visage, coudes hauts : très bon pour les épaules et la posture.", "Charge légère", "Pause 1 s"),
    "curl_poulie": _ex("Curl biceps à la poulie ou barre EZ", "Coudes fixes, pas d'élan, descente lente.", "Charge plus légère", "Tempo lent"),
    "squat_barre": _ex("Squat (barre ou Smith)", "Barre sur les trapèzes, descendez cuisses parallèles au sol, genoux dans l'axe ; commencez léger.",
                       "Squat goblet avec haltère", "Pause 2 s en bas"),
    "presse": _ex("Presse à cuisses", "Dos calé, pieds largeur d'épaules, descendez à 90° sans décoller le bassin.", "Charge plus légère", "Une jambe à la fois"),
    "leg_curl": _ex("Leg curl (ischio-jambiers)", "Contrôlez la descente (3 s), ne soulevez pas les hanches.", "Charge plus légère", "Tempo lent"),
    "leg_ext": _ex("Leg extension (quadriceps)", "Tendez les jambes sans à-coup, pause 1 s en haut.", "Charge plus légère", "Tempo lent"),
    "hip_thrust_barre": _ex("Hip thrust à la barre ou à la machine", "Haut du dos appuyé, poussez les hanches, serrez les fessiers en haut.", "Sans charge", "Charge plus lourde"),
    "mollets_machine": _ex("Mollets à la machine", "Amplitude complète, pause 1 s en haut.", "Charge plus légère", "Une jambe à la fois"),
    "crunch_poulie": _ex("Crunch à la poulie haute", "Enroulez le buste en rapprochant les côtes du bassin, sans tirer avec les bras.", "Charge plus légère", "Pause 1 s"),
}

# ---------------------------------------------------------------- métadonnées : mouvement animé, muscles, vidéo
from urllib.parse import quote_plus

MOTIONS = ["pushup", "pike", "dips", "squat", "wallsit", "lunge", "bridge", "calf", "plank", "sideplank", "deadbug",
           "birddog", "superman", "crunch", "russian", "climber", "row", "curl", "press", "lateral", "benchpress",
           "tricepsext", "pulldown", "hinge", "legext", "legcurl", "run", "walk", "rope", "bike", "jacks", "stretch",
           "st_shoulder", "st_quad", "st_catcow", "st_child", "st_hip", "st_twist", "st_calf"]

# un mouvement différent pour chaque étirement (même ordre que MOBILITY)
MOBILITY_MOTIONS = ["st_shoulder", "stretch", "st_quad", "st_catcow", "st_child", "st_hip", "st_twist", "st_calf"]

MOTION = {}
for _motion, _keys in {
    "pushup": "pompes pompes_serrees", "pike": "pike", "dips": "dips", "squat": "squat goblet squat_barre presse",
    "wallsit": "chaise_mur", "lunge": "fentes bulgare fentes_charge montees_banc",
    "bridge": "pont hip_thrust hip_thrust_barre", "calf": "mollets mollets_charge mollets_machine",
    "plank": "planche", "sideplank": "gainage_lateral", "deadbug": "dead_bug", "birddog": "bird_dog",
    "superman": "superman superman_hold ytw", "crunch": "crunch_inverse crunch_poulie", "russian": "russian",
    "climber": "mountain",
    "row": "rowing_table rowing_sac rowing_1bras rowing_2bras rowing_machine rowing_poulie face_pull oiseau",
    "curl": "curl_sac curl_halteres curl_marteau curl_poulie", "press": "dev_epaules dev_epaules_m",
    "lateral": "elev_lat", "benchpress": "dev_halteres dev_couche dev_incline ecartes_sol pec_deck",
    "tricepsext": "triceps_ext triceps_poulie", "pulldown": "tirage_vertical", "hinge": "roumain",
    "legext": "leg_ext", "legcurl": "leg_curl",
}.items():
    for _k in _keys.split():
        MOTION[_k] = _motion

PEC, TRI, EPA, DOS, BIC = "Pectoraux", "Triceps", "Épaules", "Dos", "Biceps"
QUA, FES, ISC, MOL, ABD, GAI = "Quadriceps", "Fessiers", "Ischio-jambiers", "Mollets", "Abdominaux", "Gainage"
MUSCLES = {
    "pompes": [PEC, TRI, EPA], "dips": [TRI, PEC, EPA], "pike": [EPA, TRI], "pompes_serrees": [TRI, PEC],
    "rowing_table": [DOS, BIC], "superman": [DOS, FES], "ytw": [DOS, EPA], "rowing_sac": [DOS, BIC],
    "curl_sac": [BIC], "squat": [QUA, FES], "fentes": [QUA, FES], "pont": [FES, ISC], "bulgare": [QUA, FES],
    "chaise_mur": [QUA, FES], "mollets": [MOL], "mountain": [ABD, EPA, QUA], "planche": [GAI, ABD],
    "gainage_lateral": [GAI, ABD], "dead_bug": [ABD, GAI], "bird_dog": [DOS, GAI, FES], "crunch_inverse": [ABD],
    "superman_hold": [DOS, FES], "dev_halteres": [PEC, TRI, EPA], "dev_epaules": [EPA, TRI],
    "elev_lat": [EPA], "triceps_ext": [TRI], "ecartes_sol": [PEC], "rowing_1bras": [DOS, BIC],
    "rowing_2bras": [DOS, BIC], "curl_halteres": [BIC], "curl_marteau": [BIC], "oiseau": [EPA, DOS],
    "goblet": [QUA, FES], "roumain": [ISC, FES, DOS], "fentes_charge": [QUA, FES], "hip_thrust": [FES, ISC],
    "montees_banc": [QUA, FES], "mollets_charge": [MOL], "russian": [ABD, GAI], "dev_couche": [PEC, TRI, EPA],
    "dev_incline": [PEC, EPA, TRI], "dev_epaules_m": [EPA, TRI], "pec_deck": [PEC], "triceps_poulie": [TRI],
    "tirage_vertical": [DOS, BIC], "rowing_poulie": [DOS, BIC], "rowing_machine": [DOS, BIC],
    "face_pull": [EPA, DOS], "curl_poulie": [BIC], "squat_barre": [QUA, FES], "presse": [QUA, FES],
    "leg_curl": [ISC], "leg_ext": [QUA], "hip_thrust_barre": [FES, ISC], "mollets_machine": [MOL],
    "crunch_poulie": [ABD],
}


def video_url(name):
    """Lien de recherche YouTube (pas une vidéo précise : un lien précis peut disparaître)."""
    return "https://www.youtube.com/results?search_query=" + quote_plus(f"{name} exercice technique")


for _key, _ex_dict in EX.items():
    _ex_dict["key"] = _key
    _ex_dict["motion"] = MOTION[_key]
    _ex_dict["muscles"] = list(MUSCLES[_key])
    _ex_dict["video"] = video_url(_ex_dict["name"])

# Liste d'exercices par type de séance et par matériel (dans l'ordre de la séance : gros muscles d'abord)
STRENGTH = {
    ("pousser", "aucun"): ["pompes", "pike", "dips", "pompes_serrees", "planche"],
    ("pousser", "halteres"): ["dev_halteres", "dev_epaules", "elev_lat", "triceps_ext", "pompes", "ecartes_sol"],
    ("pousser", "salle"): ["dev_couche", "dev_incline", "dev_epaules_m", "elev_lat", "pec_deck", "triceps_poulie"],
    ("tirer", "aucun"): ["rowing_table", "rowing_sac", "ytw", "superman", "curl_sac"],
    ("tirer", "halteres"): ["rowing_1bras", "rowing_2bras", "oiseau", "curl_halteres", "curl_marteau", "superman"],
    ("tirer", "salle"): ["tirage_vertical", "rowing_poulie", "rowing_machine", "face_pull", "curl_poulie", "oiseau"],
    ("jambes", "aucun"): ["squat", "fentes", "pont", "bulgare", "chaise_mur", "mollets"],
    ("jambes", "halteres"): ["goblet", "roumain", "fentes_charge", "hip_thrust", "montees_banc", "mollets_charge"],
    ("jambes", "salle"): ["squat_barre", "presse", "roumain", "leg_curl", "hip_thrust_barre", "mollets_machine"],
    ("full_body", "aucun"): ["squat", "pompes", "rowing_table", "fentes", "pont", "planche"],
    ("full_body", "halteres"): ["goblet", "rowing_1bras", "dev_epaules", "roumain", "pompes", "planche"],
    ("full_body", "salle"): ["squat_barre", "dev_couche", "tirage_vertical", "presse", "dev_epaules_m", "planche"],
    ("gainage", "aucun"): ["planche", "gainage_lateral", "dead_bug", "bird_dog", "crunch_inverse", "mountain", "superman_hold"],
    ("gainage", "halteres"): ["planche", "gainage_lateral", "dead_bug", "russian", "bird_dog", "crunch_inverse", "superman_hold"],
    ("gainage", "salle"): ["planche", "gainage_lateral", "crunch_poulie", "dead_bug", "bird_dog", "crunch_inverse", "superman_hold"],
}


def _interleave(a, b):
    out = []
    for x, y in zip(a, b):
        out += [x, y]
    return out + a[len(b):] + b[len(a):]


def strength_exercises(focus, equipment):
    """Exercices détaillés (dicts) d'une séance de renforcement, dans l'ordre."""
    if focus == "bas_du_corps":
        focus = "jambes"
    if focus == "haut_du_corps":
        ids = _interleave(STRENGTH[("pousser", equipment)], STRENGTH[("tirer", equipment)])
    else:
        ids = STRENGTH.get((focus, equipment)) or STRENGTH[(focus, "aucun")]
    return [EX[i] for i in ids]


# ---------------------------------------------------------------- cardio
CARDIO_STEADY = {
    "aucun": ["marche rapide", "footing léger", "marche rapide en côte ou dans les escaliers"],
    "halteres": ["marche rapide", "footing léger", "marche rapide en côte ou dans les escaliers"],
    "salle": ["vélo", "elliptique", "tapis de course (marche inclinée ou footing)", "rameur"],
}
CARDIO_INTERVAL = {
    "aucun": ["footing (alternance rapide / lent)", "corde à sauter", "montées d'escaliers"],
    "halteres": ["footing (alternance rapide / lent)", "corde à sauter", "circuit poids du corps (jumping jacks, squats)"],
    "salle": ["tapis de course", "vélo", "rameur"],
}
# (secondes d'effort, secondes de récupération) selon le niveau
INTERVALS = {"debutant": (45, 90), "intermediaire": (60, 90), "avance": (90, 90)}

MOBILITY = [
    ("Rotations des épaules", "10 grands cercles vers l'avant puis vers l'arrière."),
    ("Étirement des ischio-jambiers", "Jambe tendue devant, dos long, penchez-vous sans arrondir."),
    ("Étirement des quadriceps", "Talon vers la fesse, genoux joints, bassin sous le buste."),
    ("Chat-vache (dos)", "À quatre pattes, alternez dos rond et dos creux, lentement."),
    ("Posture de l'enfant", "Fesses sur les talons, bras allongés, respirez dans le dos."),
    ("Étirement des fléchisseurs de hanche", "Fente basse, genou arrière au sol, bassin vers l'avant."),
    ("Torsion du buste allongé", "Sur le dos, genoux d'un côté, épaules au sol."),
    ("Étirement des mollets", "Mains au mur, jambe arrière tendue, talon au sol."),
]

MOBILITY_INFO = [  # même ordre que MOBILITY
    ("Épaules", "Haut du dos"), ("Ischio-jambiers",), ("Quadriceps",), ("Dos", "Colonne"), ("Dos", "Hanches"),
    ("Hanches", "Fessiers"), ("Dos", "Fessiers"), ("Mollets",),
]


def mobility_exercises():
    """Les étirements sous forme de fiches (mêmes champs que les exercices)."""
    out = []
    for i, ((name, how), muscles) in enumerate(zip(MOBILITY, MOBILITY_INFO)):
        out.append({"key": f"mob_{i}", "name": name, "tip": how, "easier": "", "harder": "", "hold": True,
                    "motion": MOBILITY_MOTIONS[i], "muscles": list(muscles), "video": video_url(name)})
    return out


# Effort ressenti conseillé selon l'intensité du programme (échelle 1 à 5)
EFFORT_HINT = {
    1: "très facile : vous pouvez chanter",
    2: "facile : vous parlez sans effort",
    3: "modéré : vous parlez en petites phrases",
    4: "soutenu : quelques mots à la fois",
    5: "très dur : à réserver aux efforts courts",
}


# ---------------------------------------------------------------- séries, répétitions, repos, progression
REPS = {"force": {"debutant": "8-10", "intermediaire": "6-8", "avance": "5-8"},
        "perte_poids": {"debutant": "12-15", "intermediaire": "12-15", "avance": "12-15"},
        "endurance": {"debutant": "15-20", "intermediaire": "15-20", "avance": "15-20"},
        "bien_etre": {"debutant": "10-12", "intermediaire": "10-12", "avance": "10-12"}}
REST_SECONDS = {"force": 90, "perte_poids": 45, "endurance": 30, "bien_etre": 60}
HOLD_SECONDS = {"debutant": 20, "intermediaire": 30, "avance": 45}
BASE_SETS = {"debutant": 2, "intermediaire": 3, "avance": 4}

WEEK_THEMES = {
    1: "Semaine 1 : on apprend les gestes. Choisissez une difficulté où il vous reste 3 répétitions « en réserve ».",
    2: "Semaine 2 : même volume, on vise le haut de la fourchette de répétitions avec de beaux gestes (2 en réserve).",
    3: "Semaine 3 : c'est la semaine la plus dure, une série de plus. Il doit vous rester 1 à 2 répétitions en réserve.",
    4: "Semaine 4 : semaine allégée, une série de moins. Récupérer, c'est ce qui rend plus fort pour le prochain cycle.",
}


def sets_for_week(level, week):
    sets = BASE_SETS[level]
    if week == 3:
        return sets + 1
    if week >= 4:
        return max(2, sets - 1)
    return sets


def prescription(goal, level, week, hold=False):
    """Séries, répétitions (ou secondes de maintien), repos pour un exercice de renforcement."""
    sets = sets_for_week(level, week)
    rest = REST_SECONDS[goal]
    if hold:
        seconds = HOLD_SECONDS[level] + (5 if week == 3 else -5 if week >= 4 else 0)
        return {"sets": sets, "reps": f"{seconds} s", "rest_s": rest, "detail": f"{sets} × {seconds} s, repos {rest} s"}
    reps = REPS[goal][level]
    return {"sets": sets, "reps": reps, "rest_s": rest, "detail": f"{sets} séries × {reps} répétitions, repos {rest} s"}


def sets_reps(goal, level):
    """Compatibilité : séries et répétitions de la semaine 1."""
    return BASE_SETS[level], REPS[goal][level]


def seconds_per_exercise(goal, level, week):
    """Durée estimée d'un exercice (séries + repos) : sert à choisir combien d'exercices tiennent dans la séance."""
    sets = sets_for_week(level, week)
    return sets * (40 + REST_SECONDS[goal])


FOCUS_TIPS = {
    "strength": "Respirez : soufflez pendant l'effort, inspirez à la descente. Descendez doucement (2 secondes) : c'est là que le muscle travaille. La technique passe avant la charge.",
    "cardio_continu": "Gardez une allure où vous pouvez parler en petites phrases. Si vous êtes essoufflé, ralentissez : on construit l'endurance sans se faire mal.",
    "cardio_fractionne": "Les efforts sont rapides mais contrôlés, la récupération est vraiment lente. Si vous ne pouvez plus du tout parler pendant l'effort, ralentissez un peu.",
    "mobilite": "Pas de douleur : une tension agréable seulement. Respirez lentement et relâchez les épaules. C'est la séance idéale après une journée assise.",
    "gainage": "Ventre et fessiers serrés, dos plat, respiration continue (ne bloquez pas l'air). Mieux vaut 20 secondes bien tenues que 40 secondes en se creusant le dos.",
}


def coach_note(focus, week, level):
    """Le mot du coach pour la séance : thème de la semaine + conseil du type de séance."""
    key = "strength" if focus in STRENGTH_FOCUS and focus != "gainage" else focus
    tip = FOCUS_TIPS.get(key, FOCUS_TIPS["strength"])
    note = WEEK_THEMES[min(max(week, 1), 4)]
    return f"{note} {tip} Buvez de l'eau avant et après, et dormez assez : c'est là que vous progressez."


def warmup_detail(focus):
    if focus in STRENGTH_FOCUS:
        return ("Marche active ou vélo léger, rotations des épaules et des hanches, puis 1 série très légère "
                "du premier exercice pour préparer les articulations.")
    if focus.startswith("cardio"):
        return "Marche progressive pendant 3 à 5 minutes, puis accélérez doucement jusqu'à votre allure de départ."
    return "Marche tranquille, quelques rotations des articulations, respiration lente."
