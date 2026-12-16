"""Prueba de la cartera en monedas que NO se usaron para encontrarla. Uso: python3 fuera_muestra.py carpeta_larga XRP,LTC,..."""
import json, sys, numpy as np, importlib.util
import estrategias as E
from examen import agg
spec = importlib.util.spec_from_file_location("rv", "revision.py"); src = open("revision.py").read().split("H1 = {c:")[0]
rv = {}; exec(compile(src.replace("D, OUT = sys.argv[1], sys.argv[2]", "D = None"), "revision", "exec"), rv)
D = sys.argv[1]; COINS = sys.argv[2].split(",")
Y = [1667260800e3, 1702771200e3, 1734393600e3, 1765929600e3, 2e12]
btcA = np.array(json.load(open(f"{D}/BTC_1h.json"))); btc = dict(zip(btcA[:, 0], btcA[:, 4]))
tot = {k: [] for k in "GHIJ"}
for c in COINS:
    A1 = np.array(json.load(open(f"{D}/{c}_1h.json"))); line = f"{c:<5}"
    for sid in "GHIJ":
        name, fn, tf, slm, tpm, hold, _, _ = rv["CART"][sid]
        a = A1 if tf == 60 else agg(A1, tf)
        k = {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}
        b = np.array([btc.get(x, np.nan) for x in k["t"]]); b = np.where(np.isnan(b), k["c"], b)
        L, S = fn(k, b); tr = rv["trades"](k, L, S, slm, tpm, hold); r = [t["r"] for t in tr]
        for t in tr: tot[sid].append((t["t"], t["r"]))
        line += f" | {sid} {np.mean(r) if r else 0:+.2f} ({len(r)})"
    print(line)
print("\nTotal en monedas nuevas, por año (nov22-dic23 / dic23-dic24 / dic24-dic25 / dic25-dic26):")
for sid, v in tot.items():
    ys = [np.mean([r for t, r in v if Y[i] <= t < Y[i + 1]]) for i in range(4)]
    print(f"  {sid}: {len(v)} ops, media {np.mean([r for _, r in v]):+.3f} | años " + " ".join(f"{y:+.2f}" for y in ys))
allr = [r for v in tot.values() for _, r in v]; print(f"  Cartera entera: {len(allr)} ops, media {np.mean(allr):+.3f}")
