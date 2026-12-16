"""Estudio de la gestión de la operación para la cartera de Vigía (4 años de Kraken, 1 h).
Prueba para cada estrategia: distancia de stop y de objetivo (rejilla), stop a la entrada, cierre parcial y stop que persigue al precio (Chandelier).
Uso: python3 gestion.py carpeta_datos_largo"""
import json, sys, numpy as np
from numba import njit
src = open("revision.py").read().split("H1 = {c:")[0].replace("D, OUT = sys.argv[1], sys.argv[2]", "D = None")
g = {}; exec(src, g); E = g["E"]
from examen import agg
D = sys.argv[1]
Y = [1667260800e3, 1702771200e3, 1734393600e3, 1765929600e3, 2e12]

@njit(cache=True)
def sim(h, l, c, A, sig, slm, tpm, hold, mode, trail):
    # mode 0 = objetivo total; 1 = stop a la entrada a +1R; 2 = mitad a +1R y resto al objetivo; 3 = sin objetivo, stop que persigue a 'trail' ATR
    n = len(c); out_t = []; out_r = []; free = 0
    for i in range(300, n - 1):
        d = sig[i]
        if d == 0 or i < free: continue
        e = c[i]; sl = A[i] * slm; tp = A[i] * tpm; stop = e - d * sl; half = False; got = 0.0; fees = 0.0002
        best = e; last = min(n - 1, i + hold); j = i + 1; done = False
        while j <= last:
            if (d > 0 and l[j] <= stop) or (d < 0 and h[j] >= stop):
                q = 0.5 if half else 1.0; got += q * (stop - e) * d; fees += q * 0.0007; done = True; break
            if mode != 3 and ((d > 0 and h[j] >= e + tp) or (d < 0 and l[j] <= e - tp)):
                q = 0.5 if half else 1.0; got += q * tp; fees += q * 0.0002; done = True; break
            if (mode == 1 or mode == 2) and not half and ((d > 0 and h[j] >= e + sl) or (d < 0 and l[j] <= e - sl)):
                if mode == 2: got += 0.5 * sl; fees += 0.0001; half = True
                stop = e + d * e * 0.001
                if mode == 1: half = False
            if mode == 3:
                best = max(best, h[j]) if d > 0 else min(best, l[j])
                ns = best - d * trail * A[j]
                if (d > 0 and ns > stop) or (d < 0 and ns < stop): stop = ns
            j += 1
        if not done:
            j = last; q = 0.5 if half else 1.0; got += q * (c[j] - e) * d; fees += q * 0.0005
        out_t.append(i); out_r.append((got / e - fees) / (sl / e)); free = j + 1
    return np.array(out_t), np.array(out_r)

H1 = {c: np.array(json.load(open(f"{D}/{c}_1h.json"))) for c in ["BTC", "ETH", "SOL"]}
btc = dict(zip(H1["BTC"][:, 0], H1["BTC"][:, 4]))
prep = {}
for sid in "GHI":
    name, fn, tf, slm0, tpm0, hold, _, _ = g["CART"][sid]; L_ = []
    for c in H1:
        a = H1[c] if tf == 60 else agg(H1[c], tf)
        k = {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}
        b = np.array([btc.get(x, np.nan) for x in k["t"]]); b = np.where(np.isnan(b), k["c"], b); Lg, Sg = fn(k, b)
        n = len(k["c"]); s = np.zeros(n, np.int64)
        if Lg is not None: s[np.nan_to_num(Lg).astype(bool)] = 1
        if Sg is not None: s[np.nan_to_num(Sg).astype(bool)] = -1
        L_.append((k, E.atr(k), s))
    prep[sid] = (name, tf, slm0, tpm0, hold, L_)

def run(sid, slm, tpm, mode=0, trail=0.0, hold=None):
    name, tf, _, _, hold0, L_ = prep[sid]; hold = hold or hold0; T = []; R = []
    for k, A, s in L_:
        ti, r = sim(k["h"], k["l"], k["c"], A, s, slm, tpm, hold, mode, trail); T += list(k["t"][ti]); R += list(r)
    T = np.array(T); R = np.array(R); ys = [R[(T >= Y[i]) & (T < Y[i + 1])].mean() if ((T >= Y[i]) & (T < Y[i + 1])).any() else np.nan for i in range(4)]
    o = np.argsort(T); eq = np.cumsum(R[o]); dd = (eq - np.maximum.accumulate(eq)).min() if len(eq) else 0
    return R.mean(), (R > 0).mean(), ys, dd, len(R)
def fmt(x): m, w, ys, dd, n = x; return f"media {m:+.2f} · acierto {w*100:3.0f} % · años " + " ".join(f"{y:+.2f}" for y in ys) + f" · bache {dd:5.1f} · {n} ops"

for sid in "GHI":
    name, tf, slm0, tpm0, hold, _ = prep[sid]
    print(f"\n===== {sid} · {name} (ahora: stop {slm0} ATR, objetivo {tpm0} ATR, máx. {hold} velas)")
    print("  Rejilla stop × objetivo (media por operación; ✓ = gana los 4 años):")
    print("        obj→ " + " ".join(f"{t:>7}" for t in (1, 1.5, 2, 3, 4, 6, 8)))
    for s in (1, 1.5, 2, 2.5, 3):
        row = []
        for t in (1, 1.5, 2, 3, 4, 6, 8):
            m, w, ys, dd, n = run(sid, s, t); row.append(f"{m:+.2f}{'✓' if all(y > 0 for y in ys) else ' '}")
        print(f"  stop {s:>3}: " + " ".join(f"{x:>7}" for x in row))
    print("  Gestión con el stop y objetivo actuales:")
    print("   objetivo total (ahora)          " + fmt(run(sid, slm0, tpm0, 0)))
    print("   stop a la entrada a +1          " + fmt(run(sid, slm0, tpm0, 1)))
    print("   mitad a +1, resto al objetivo   " + fmt(run(sid, slm0, tpm0, 2)))
    for tr in (2, 3, 4): print(f"   sin objetivo, persigue a {tr} ATR   " + fmt(run(sid, slm0, 99, 3, float(tr), hold * 4)))
    print("   tiempo máximo ×0,5 / ×2:        " + fmt(run(sid, slm0, tpm0, 0, 0, max(2, hold // 2))) + " | " + fmt(run(sid, slm0, tpm0, 0, 0, hold * 2)))
