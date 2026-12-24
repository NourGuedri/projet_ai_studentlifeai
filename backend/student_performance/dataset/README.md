# Dataset

Placez ici le fichier ORIGINAL `student-mat.csv` (séparateur `;`).

- UCI : https://archive.ics.uci.edu/dataset/320/student+performance
- Kaggle : https://www.kaggle.com/datasets/uciml/student-alcohol-consumption

Le fichier ne doit jamais être modifié : aucune colonne `Pass_Fail` n'est ajoutée.
La cible de classification est calculée en mémoire : `(df["G3"] >= 10).astype(int)`.
