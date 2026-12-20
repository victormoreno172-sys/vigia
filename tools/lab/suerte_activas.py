"""Prueba de suerte de las estrategias activas G, H e I: la misma señal con las fechas desplazadas al azar
(mismo desplazamiento en todas las monedas). ¿Cuántas veces sale una media igual o mejor que la real?
Uso: python3 suerte_activas.py carpeta_datos_largo [repeticiones]"""
import sys, numpy as np
import examen_catalogo as X, estrategias as E
X.D = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
exec("COINS = " + open("revision.py").read().split("def trades")[0].split("COINS = ")[1])
rng = np.random.default_rng(20)
for sid in ("G", "H", "I"):
    _, fn, tf, slm, tpm, hold, *_ = CART[sid]
    for lab, mon in (("grandes", X.MAJ), ("control", X.CTRL)):
        K = {c: X.load(c, tf) for c in mon}; A = {c: E.atr(K[c]) for c in mon}; SG = {}
        for c in mon:
            L, S = fn(K[c], K[c]["c"]); s = np.zeros(len(K[c]["c"]), np.int64)
            if L is not None: s[np.nan_to_num(L).astype(bool)] = 1
            if S is not None: s[np.nan_to_num(S).astype(bool)] = -1
            SG[c] = s
        def med(f):
            r = [X.sim_fixed(K[c]["h"], K[c]["l"], K[c]["c"], A[c], SG[c] if f == 0 else np.roll(SG[c], int(f * len(SG[c]))), slm, tpm, hold)[1] for c in mon]
            return np.concatenate(r)
        real = med(0); ms = np.array([med(rng.uniform(.03, .97)).mean() for _ in range(N)])
        print(f"{sid} {lab}: real {real.mean():+.3f} ({len(real)} ops) · al azar {ms.mean():+.3f} (percentil 99: {np.percentile(ms, 99):+.3f}) · la igualan {(ms >= real.mean()).sum()} de {N} ({100 * (ms >= real.mean()).mean():.2f} %)", flush=True)
