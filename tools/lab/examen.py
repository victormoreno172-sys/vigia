"""Examen de estrategias: un año de Kraken, comisiones incluidas, con parte reservada que no se usa para elegir.
Uso: python3 examen.py carpeta_datos [salida.json]
Aprueba si: ≥40 operaciones; media ≥ +0,10 en los 8 primeros meses; media ≥ +0,05 en los 4 últimos (reservados, ≥10 ops);
gana en al menos 2 de las 3 monedas; y sigue ganando con los periodos ×0,7 y ×1,4."""
import json, sys, numpy as np
import estrategias as E
D = sys.argv[1] if len(sys.argv) > 1 else "datos"; OUT = sys.argv[2] if len(sys.argv) > 2 else None
COST = 0.0012
COINS = ["BTC", "ETH", "SOL"]
EXITS = {"T": (1.5, 3.0), "M": (1.5, 1.5)}

def agg(a, tf):
    t = a[:, 0]; g = (t // 1000 // (tf * 60)).astype(np.int64); _, st = np.unique(g, return_index=True); en = np.r_[st[1:], len(a)]
    return np.array([[g[s_] * tf * 60 * 1000, a[s_, 1], a[s_:e, 2].max(), a[s_:e, 3].min(), a[e - 1, 4], a[s_:e, 5].sum()] for s_, e in zip(st, en)])

def load(tf):
    raw = {c: np.array(json.load(open(f"{D}/{c}_15m.json"))) for c in COINS}
    K = {}
    for c in COINS:
        a = agg(raw[c], tf); fr = np.array(json.load(open(f"{D}/{c}_funding.json")))
        idx = np.searchsorted(fr[:, 0], a[:, 0], side="right") - 1
        K[c] = {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "fr": np.where(idx >= 0, fr[np.clip(idx, 0, None), 1], 0.0),
                "tf": tf, "bpd": 1440 // tf, "coin": c}
    bt = dict(zip(K["BTC"]["t"], K["BTC"]["c"]))
    for c in COINS:
        K[c]["btc"] = np.array([bt.get(t, np.nan) for t in K[c]["t"]]); K[c]["cut"] = int(len(K[c]["c"]) * 8 / 12)
    return K

def sim(k, sig, d, ex, hold):
    o, h, l, c, t = k["o"], k["h"], k["l"], k["c"], k["t"]; A = E.atr(k); n = len(c); sl, tp = EXITS[ex]
    out = []; free = 0
    for i in np.flatnonzero(np.nan_to_num(sig).astype(bool)):
        if i < 220 or i < free or i >= n - 1: continue
        e = o[i + 1]; D_ = A[i] * sl; P = A[i] * tp; res = None
        for j in range(i + 1, min(n, i + 1 + hold)):
            if d > 0:
                if l[j] <= e - D_: res = -D_; break
                if h[j] >= e + P: res = P; break
            else:
                if h[j] >= e + D_: res = -D_; break
                if l[j] <= e - P: res = P; break
        if res is None: j = min(n - 1, i + hold); res = (c[j] - e) * d
        out.append((i, (res / e - COST) / (D_ / e))); free = j + 1
    return out

def main():
    rows = []
    for tf in (60, 240):
        K = load(tf); hold = 48 if tf == 60 else 30
        for name, (fn, exits, school) in E.E.items():
            for ex in exits:
                R = {}
                for s in (0.7, 1.0, 1.4):
                    allr = []
                    for c in COINS:
                        k = K[c]
                        try: L, S = fn(k, s)
                        except Exception as err: print("ERROR", name, err); L = S = np.zeros(len(k["c"]), bool)
                        for d, sig in ((1, L), (-1, S)):
                            for i, r in sim(k, sig, d, ex, hold): allr.append((c, i, i >= k["cut"], r))
                    R[s] = allr
                a = R[1.0]
                if not a: continue
                r = np.array([x[3] for x in a]); tr = np.array([x[3] for x in a if not x[2]]); ho = np.array([x[3] for x in a if x[2]])
                per = {c: np.mean([x[3] for x in a if x[0] == c]) if any(x[0] == c for x in a) else np.nan for c in COINS}
                rob = [np.mean([x[3] for x in R[s]]) if R[s] else np.nan for s in (0.7, 1.4)]
                ok = (len(r) >= 40 and len(tr) and tr.mean() >= 0.10 and len(ho) >= 10 and ho.mean() >= 0.05
                      and sum(1 for v in per.values() if v == v and v > 0) >= 2 and all(v == v and v > 0 for v in rob))
                rows.append(dict(nombre=name, escuela=school, tf=tf, salida=ex, n=len(r), media=float(r.mean()), acierto=float((r > 0).mean()),
                                 entreno=float(tr.mean()) if len(tr) else None, reservado=float(ho.mean()) if len(ho) else None, n_res=len(ho),
                                 monedas={k_: (None if v != v else float(v)) for k_, v in per.items()}, robustez=[None if v != v else float(v) for v in rob], aprueba=bool(ok)))
                print(("✅" if ok else "  "), f"{tf:>3}m {ex} {name[:58]:<58} n={len(r):4d} media {r.mean():+.2f} entreno {tr.mean() if len(tr) else 0:+.2f} reservado {ho.mean() if len(ho) else 0:+.2f}({len(ho)}) monedas " + " ".join(f"{v:+.2f}" for v in per.values()) + " robustez " + " ".join(f"{v:+.2f}" for v in rob), flush=True)
    if OUT: json.dump(rows, open(OUT, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
