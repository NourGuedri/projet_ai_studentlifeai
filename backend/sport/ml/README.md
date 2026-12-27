# ML du module Sport — pipeline en 7 étapes

Question : **quel programme sportif un étudiant peut-il tenir dans la durée, tout en atteignant son objectif ?**

| Étape | Script | Cours | Contenu |
|---|---|---|---|
| 1 | `01_donnees.py` | Ch. 1 (cycle de vie) | Jeu de données **synthétique** (4 000 profils), règles inspirées de l'OMS |
| 2 | `02_nettoyage.py` | Ch. 1 | Doublons, valeurs aberrantes, valeurs manquantes (médiane) |
| 3 | `03_features.py` | Ch. 1 | 5 variables calculées, corrélations, graphiques |
| 4 | `04_regression.py` | Ch. 2 et 3 | Régression de **adherence** : linéaire, descente de gradient, arbre, Random Forest, XGBoost. Métriques RMSE, MAE, MSE, MAPE, EV, R² |
| 5 | `05_classification.py` | Ch. 3 et 4 | Classification de **dropout** : régression logistique, SVM (noyaux linéaire, polynomial, RBF), arbre, forêt, XGBoost. Découpage 2/3 - 1/3 |
| 6 | `06_evaluation.py` | Ch. 1 | Validation croisée 5 plis, choix du seuil, importance des variables |
| 7 | `train.py` | | Entraîne les meilleurs modèles et écrit `models/*.joblib` + `metrics.json` |

## Pipeline 2 — données réelles (dataset Kaggle « Gym Members Exercise », 973 adhérents)

| Étape | Script | Cours | Contenu |
|---|---|---|---|
| 1-3 | `08_gym_exploration.py` | Ch. 1 | Nettoyage, corrélations, et test : le type de séance (Yoga, HIIT…) n'est **pas** prédictible, on ne l'utilise pas |
| 4 | `09_gym_calories.py` | Ch. 2 et 3 | Régression des **calories** par séance : linéaire, descente de gradient, arbre, forêt, XGBoost |
| 5 | `10_gym_niveau.py` | Ch. 3 et 4 | Classification du **niveau** (3 classes) : logistique multinomiale, SVM (3 noyaux), arbre, forêt, XGBoost |
| 6 | `train_gym.py` | | Entraîne les meilleurs modèles : `models/gym_calories.joblib`, `models/gym_level.joblib` |

Ordre : `py 08_gym_exploration.py`, `py 09_gym_calories.py`, `py 10_gym_niveau.py`, `py train_gym.py`.
Les données sont dans `gym_data/` (source à citer dans le rapport ; vérifier la licence sur la page Kaggle du jeu de données).

`sport_common.py` (colonnes, métriques), `sport_zoo.py` (les modèles comparés) et `sport_predict.py` (prédiction) sont partagés.

## Lancer le pipeline

```
cd backend\sport\ml
pip install -r requirements-ml.txt
py 01_donnees.py
py 02_nettoyage.py
py 03_features.py
py 04_regression.py
py 05_classification.py
py 06_evaluation.py
py train.py
```
Les résultats sont dans `models/` (tableaux CSV, `evaluation.json`) et `figures/` (graphiques). Le dossier `dataset/` est recréé par l'étape 1 (non versionné).

## Limites (à dire à l'oral)
- Dataset gym : adhérents de 18 à 59 ans (moyenne 39 ans), pas des étudiants ; séances de 30 à 120 min seulement (la régression linéaire extrapole pour les séances plus courtes) ; calories plutôt élevées (≈ 12 kcal/min en moyenne) : l'application les affiche comme un ordre de grandeur. Il ne contient ni abandon ni adhérence, d'où le jeu synthétique du pipeline 1.
- Les données sont **synthétiques** : il n'existe pas de jeu public reliant profil d'étudiant, emploi du temps et abandon d'un programme. Les modèles apprennent donc les règles que nous avons écrites (plus du bruit) ; leurs scores ne mesurent pas la performance sur de vraies personnes.
- Amélioration prévue : ré-entraîner avec les vraies séances de la table `Session` (faites / manquées).
- Programme de remise en forme général, sans valeur médicale.
