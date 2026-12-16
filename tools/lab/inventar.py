"""Buscador de estrategias nuevas con 4 años de Kraken (velas de 1 h y 4 h).
Protocolo (para no engañarnos):
  · años 1-2 (nov 2022 – dic 2024): se busca;
  · año 3 (dic 2024 – dic 2025): se valida (solo pasan las que siguen ganando);
  · año 4 (dic 2025 – dic 2026): examen final, se mira UNA vez al final.
Cada estrategia = 2 condiciones + dirección + salida. Entrada con orden límite al cierre de la vela; comisiones de Kraken incluidas.
Uso: python3 inventar.py carpeta_datos_largo salida.json"""
import json, sys, itertools, numpy as np
from numba import njit
import estrategias as E
from examen import agg
D = sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else "datos_largo"; OUT = sys.argv[2] if len(sys.argv) > 2 and __name__ == "__main__" else None
COINS = ["BTC", "ETH", "SOL"]
Y = [1667260800e3, 1702771200e3, 1734393600e3, 1765929600e3, 2e12]  # cortes de año
EXITS = {"T": (1.5, 3.0), "M": (1.0, 1.0), "L": (2.0, 6.0)}

@njit(cache=True)
def outcomes(h, l, c, atr, d, slm, tpm, hold):
    n = len(c); R = np.full(n, np.nan); X = np.zeros(n, np.int64)
    for i in range(n - 1):
        e = c[i]; sl = atr[i] * slm; tp = atr[i] * tpm; res = np.nan; xf = 0.0005; j = i + 1; last = min(n - 1, i + hold)
        while j <= last:
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; xf = 0.0007; break
            if (d > 0 and h[j] >= e + tp) or (d < 0 and l[j] <= e - tp): res = tp; xf = 0.0002; break
            j += 1
        if np.isnan(res): j = last; res = (c[j] - e) * d
        R[i] = (res / e - 0.0002 - xf) / (sl / e); X[i] = j
    return R, X

@njit(cache=True)
def take(mask, R, X, start):
    n = len(mask); idx = []; free = 0
    for i in range(start, n - 1):
        if mask[i] and i >= free and not np.isnan(R[i]): idx.append(i); free = X[i] + 1
    return np.array(idx, np.int64)

def load(c, tf):
    a = np.array(json.load(open(f"{D}/{c}_1h.json")))
    if tf > 60: a = agg(a, tf)
    return {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}

def conditions(k, btc, disc):
    c, h, l, o, v, t = k["c"], k["h"], k["l"], k["o"], k["v"], k["t"]; n = len(c); A = E.atr(k); bpd = k["bpd"]
    C = {}
    e200 = E.ema(c, 200); e50 = E.ema(c, 50); e20 = E.ema(c, 20)
    C["tendencia alcista (precio sobre media 200)"] = c > e200; C["tendencia bajista (precio bajo media 200)"] = c < e200
    sl50 = e50 - E.prev(e50, 10); C["media 50 subiendo"] = sl50 > 0; C["media 50 bajando"] = sl50 < 0
    def q(x, name, qs=(0.2, 0.8)):
        lo, hi = np.nanquantile(x[disc], qs); C[name + " muy bajo"] = x < lo; C[name + " muy alto"] = x > hi
    for kk, lab in ((6, "6 velas"), (bpd, "24 h"), (3 * bpd, "3 días")): q(c / E.prev(c, kk) - 1, f"rentabilidad {lab}")
    r14 = E.rsi(c, 14); C["RSI<30"] = r14 < 30; C["RSI>70"] = r14 > 70; C["RSI 40-60"] = (r14 > 40) & (r14 < 60)
    r2 = E.rsi(c, 2); C["RSI2<10"] = r2 < 10; C["RSI2>90"] = r2 > 90
    atrp = A / c; q(atrp, "volatilidad")
    sd = E.std(c, 20); bw = 4 * sd / e20; C["bandas de Bollinger en mínimo (calma)"] = bw < E.rmin(bw, 120) * 1.1
    C["rompe máximo de 20 velas"] = c > E.prev(E.rmax(h, 20)); C["rompe mínimo de 20 velas"] = c < E.prev(E.rmin(l, 20))
    C["rompe máximo de 100 velas"] = c > E.prev(E.rmax(h, 100)); C["rompe mínimo de 100 velas"] = c < E.prev(E.rmin(l, 100))
    z = (c - e20) / A; C["muy por debajo de la media 20 (−2 ATR)"] = z < -2; C["muy por encima de la media 20 (+2 ATR)"] = z > 2
    ibs = (c - l) / np.maximum(h - l, 1e-12); C["cierra en el 20 % bajo de la vela"] = ibs < 0.2; C["cierra en el 20 % alto de la vela"] = ibs > 0.8
    C["vela grande (>2 ATR)"] = (h - l) > 2 * E.prev(A)
    C["volumen alto (2× la media)"] = v > 2 * E.prev(E.sma(v, 50))
    hh = E.rmax(h, bpd); ll = E.rmin(l, bpd); pos = (c - ll) / np.maximum(hh - ll, 1e-12)
    C["en el 20 % bajo del rango de 24 h"] = pos < 0.2; C["en el 20 % alto del rango de 24 h"] = pos > 0.8
    hr = (t // 3600000 % 24).astype(int); dow = ((t // 86400000 + 3) % 7).astype(int)
    if k["tf"] == 60:
        for a_, b_ in ((0, 6), (6, 12), (12, 18), (18, 24)): C[f"hora {a_}-{b_} UTC"] = (hr >= a_) & (hr < b_)
    C["fin de semana"] = dow >= 5; C["entre semana"] = dow < 5
    if btc is not None:
        br = btc / E.prev(btc, bpd) - 1; C["Bitcoin sube >2 % en 24 h"] = br > 0.02; C["Bitcoin baja >2 % en 24 h"] = br < -0.02
        C["Bitcoin sobre su media 200"] = btc > E.ema(btc, 200); C["Bitcoin bajo su media 200"] = btc < E.ema(btc, 200)
    return {k_: np.nan_to_num(v_).astype(bool) for k_, v_ in C.items()}

def main():
    res = []
    for tf in (60, 240):
        hold = 48 if tf == 60 else 30
        K = {c: load(c, tf) for c in COINS}; btc = dict(zip(K["BTC"]["t"], K["BTC"]["c"]))
        data = {}
        for c in COINS:
            k = K[c]; disc = k["t"] < Y[2]; b = np.array([btc.get(x, np.nan) for x in k["t"]])
            b = np.where(np.isnan(b), k["c"], b)
            Cn = conditions(k, b, disc); A = E.atr(k); out = {}
            for d in (1, -1):
                for ex, (sl, tp) in EXITS.items(): out[(d, ex)] = outcomes(k["h"], k["l"], k["c"], A, d, sl, tp, hold)
            yr = np.searchsorted(np.array(Y), k["t"], side="right") - 1
            data[c] = (Cn, out, yr)
        names = list(data["BTC"][0].keys())
        print(f"{tf} min: {len(names)} condiciones → {len(names)*(len(names)-1)//2*2*len(EXITS)} combinaciones", flush=True)
        for a_, b_ in itertools.combinations(names, 2):
            for d in (1, -1):
                for ex in EXITS:
                    per = []
                    for c in COINS:
                        Cn, out, yr = data[c]; m = Cn[a_] & Cn[b_]
                        R, X = out[(d, ex)]; idx = take(m, R, X, 300)
                        if len(idx): per.append((c, R[idx], yr[idx]))
                    if not per: continue
                    r = np.concatenate([p[1] for p in per]); y = np.concatenate([p[2] for p in per]); cc = np.concatenate([[p[0]] * len(p[1]) for p in per])
                    y1, y2, y3, y4 = (r[y == i] for i in range(4))
                    d12 = np.r_[y1, y2]
                    if len(d12) < 60 or len(y1) < 20 or len(y2) < 20: continue
                    if d12.mean() < 0.15 or y1.mean() <= 0 or y2.mean() <= 0: continue
                    coins_pos = sum(1 for x in COINS if (cc[(y < 2)] == x).sum() >= 10 and r[(y < 2) & (cc == x)].mean() > 0)
                    if coins_pos < 2: continue
                    res.append(dict(tf=tf, a=a_, b=b_, dir="largo" if d > 0 else "corto", salida=ex, n12=len(d12), m12=float(d12.mean()),
                                    t12=float(d12.mean() / (d12.std() / np.sqrt(len(d12)))), m1=float(y1.mean()), m2=float(y2.mean()),
                                    n3=len(y3), m3=float(y3.mean()) if len(y3) else None, n4=len(y4), m4=float(y4.mean()) if len(y4) else None))
    print("candidatas tras la búsqueda (años 1-2):", len(res))
    val = [x for x in res if x["n3"] >= 20 and x["m3"] is not None and x["m3"] > 0.05]
    print("siguen ganando en la validación (año 3):", len(val))
    val.sort(key=lambda x: -(x["m12"] * x["n12"] + x["m3"] * x["n3"]) / (x["n12"] + x["n3"]))
    for x in val[:25]:
        print(f"{x['tf']:>3}m {x['dir']:<5} {x['salida']}  {x['a']} + {x['b']}  | años1-2 {x['m12']:+.2f} ({x['n12']}) t={x['t12']:.1f} | año3 {x['m3']:+.2f} ({x['n3']}) | AÑO 4 (final) {x['m4'] if x['m4'] is None else round(x['m4'],2):+} ({x['n4']})")
    if OUT: json.dump({"todas": res, "validadas": val}, open(OUT, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
