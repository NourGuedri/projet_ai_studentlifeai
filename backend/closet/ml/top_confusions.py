import json, sys
t = sys.argv[1] if len(sys.argv) > 1 else "color"
m = json.load(open("models/metrics.json", encoding="utf-8"))["targets"][t]["test"]
c, cm = m["classes"], m["confusion_matrix"]
pairs = sorted(((cm[i][j], c[i], c[j]) for i in range(len(c)) for j in range(len(c)) if i != j), reverse=True)[:10]
for n, a, b in pairs:
    print(f"{n:4d}  {a} -> {b}")