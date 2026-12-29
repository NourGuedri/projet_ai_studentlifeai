import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import log_loss

from predict import MODEL_PATH, _columns, load_bundle
from preprocess import TARGET_COLUMNS, build_dataframe, load_features, split_indices

HERE = Path(__file__).parent
p = argparse.ArgumentParser()
p.add_argument("--target", default="type", choices=list(TARGET_COLUMNS))
p.add_argument("--data", default=str(HERE / "dataset"))
p.add_argument("--model", default=str(MODEL_PATH))
p.add_argument("--min-color-count", type=int, default=200)
a = p.parse_args()

bundle = load_bundle(a.model)
entry = bundle["targets"][a.target]
df, images = build_dataframe(a.data, a.min_color_count)
X = load_features(df, images, cache_dir=Path(a.data) / "processed")
_, test_idx = split_indices(df)
lookup = {c: i for i, c in enumerate(entry["classes"])}
y = df[TARGET_COLUMNS[a.target]].map(lookup).to_numpy()[test_idx]
P = entry["pipeline"].predict_proba(X[test_idx][:, _columns(entry["groups"])])
pred, top = P.argmax(1), P.max(1)
wrong = pred != y
srt = np.sort(P, axis=1)[:, ::-1]

print(f"\nCible : {a.target} (modèle : {entry['best']})  |  {len(y)} images de test")
print(f"Accuracy                              : {1 - wrong.mean():.3f}")
print(f"Perte logarithmique (plus bas = mieux): {log_loss(y, P, labels=range(len(lookup))):.3f}")
print(f"Confiance moyenne si BONNE réponse    : {top[~wrong].mean():.2f}")
if wrong.any():
    print(f"Confiance moyenne si ERREUR           : {top[wrong].mean():.2f}")
    for t in (0.6, 0.8):
        print(f"Erreurs avec confiance > {t:.0%}         : {(top[wrong] > t).mean():.0%} des erreurs")
    print(f"Valeurs distinctes du top-1 sur les erreurs (arrondi 1 %) : {len(np.unique(np.round(top[wrong], 2)))} "
          f"pour {wrong.sum()} erreurs")
    print("Exemples d'erreurs (top-1, top-2) :", [tuple(map(float, np.round(r, 2))) for r in srt[wrong][:6, :2]])
print("\nTranche de confiance -> part réellement juste")
for lo, hi in [(0, .4), (.4, .6), (.6, .8), (.8, .9), (.9, 1.01)]:
    m = (top >= lo) & (top < hi)
    if m.sum():
        print(f"  {lo:.0%}-{min(hi, 1):.0%} : {(~wrong[m]).mean():.0%} juste  ({m.sum()} images)")