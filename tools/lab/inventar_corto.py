"""Buscador de estrategias de CORTO PLAZO (velas de 15 y 30 min) con 4 años de Kraken.
Mismo protocolo estricto: años 1-2 se busca, año 3 se valida, año 4 examen final, y después 10 monedas de control.
Costes: entrada con orden límite (0,02 %), objetivo con orden límite (0,02 %), stop a mercado (0,05 % + 0,02 % de deslizamiento).
Uso: python3 inventar_corto.py carpeta salida.json"""
import json, sys, itertools, numpy as np
import estrategias as E
from examen import agg
from inventar import outcomes, take, conditions, Y
D = sys.argv[1] if len(sys.argv) > 1 else "datos_largo"; OUT = sys.argv[2] if len(sys.argv) > 2 else None
COINS = ["BTC", "ETH", "SOL"]; CTRL = "XRP,LTC,DOGE,ADA,DOT,NEAR,LINK,AVAX,BCH,XMR".split(",")
EXITS = {"T": (1.5, 3.0), "M": (1.0, 1.0), "L": (2.0, 6.0), "R": (1.0, 2.0)}

def load(c, tf):
    a = np.array(json.load(open(f"{D}/{c}_15m.json")))
    if tf > 15: a = agg(a, tf)
    return {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}

def intradia(k):
    t, c, h, l, v = k["t"], k["c"], k["h"], k["l"], k["v"]; n = len(c); A = E.atr(k)
    day = (t // 86400000).astype(np.int64); hr = (t // 3600000 % 24).astype(int); C = {}
    # VWAP del día, máximo/mínimo de ayer, rango de las 2 primeras horas (UTC)
    vw = np.zeros(n); pdh = np.full(n, np.nan); pdl = np.full(n, np.nan); orh = np.full(n, np.nan); orl = np.full(n, np.nan)
    cur = -1; pv = vv = 0.0; dh = dl = ph = pl = np.nan; oh = -1e18; ol = 1e18
    for i in range(n):
        if day[i] != cur:
            if cur != -1: ph, pl = dh, dl
            cur = day[i]; pv = vv = 0.0; dh, dl = h[i], l[i]; oh, ol = -1e18, 1e18
        else: dh = max(dh, h[i]); dl = min(dl, l[i])
        tp = (h[i] + l[i] + c[i]) / 3; pv += tp * v[i]; vv += v[i]; vw[i] = pv / vv if vv > 0 else c[i]
        pdh[i], pdl[i] = ph, pl
        if hr[i] < 2: oh = max(oh, h[i]); ol = min(ol, l[i])
        else: orh[i], orl[i] = oh, ol
    z = (c - vw) / A
    C["muy por debajo de la VWAP del día (−2 ATR)"] = z < -2; C["muy por encima de la VWAP del día (+2 ATR)"] = z > 2
    C["cruza la VWAP hacia arriba"] = E.cross_up(c, vw); C["cruza la VWAP hacia abajo"] = E.cross_dn(c, vw)
    C["rompe el máximo de ayer"] = E.cross_up(c, pdh); C["rompe el mínimo de ayer"] = E.cross_dn(c, pdl)
    C["toca el mínimo de ayer y cierra encima"] = (l <= pdl) & (c > pdl); C["toca el máximo de ayer y cierra debajo"] = (h >= pdh) & (c < pdh)
    C["rompe el rango de las 2 primeras horas (arriba)"] = (hr >= 2) & E.cross_up(c, orh); C["rompe el rango de las 2 primeras horas (abajo)"] = (hr >= 2) & E.cross_dn(c, orl)
    for a_, b_, nm in ((0, 7, "Asia"), (7, 13, "Londres"), (13, 21, "Nueva York")): C[f"sesión de {nm}"] = (hr >= a_) & (hr < b_)
    return {k_: np.nan_to_num(v_).astype(bool) for k_, v_ in C.items()}

def build(tf, coins):
    K = {c: load(c, tf) for c in coins + (["BTC"] if "BTC" not in coins else [])}
    btc = dict(zip(K["BTC"]["t"], K["BTC"]["c"])); hold = {15: 32, 30: 24}[tf]; data = {}
    for c in coins:
        k = K[c]; disc = k["t"] < Y[2]; b = np.array([btc.get(x, np.nan) for x in k["t"]]); b = np.where(np.isnan(b), k["c"], b)
        Cn = conditions(k, b, disc); Cn.update(intradia(k))
        for kk in list(Cn):
            if kk.startswith("hora "): del Cn[kk]
        A = E.atr(k); out = {(d, ex): outcomes(k["h"], k["l"], k["c"], A, d, sl, tp, hold) for d in (1, -1) for ex, (sl, tp) in EXITS.items()}
        data[c] = (Cn, out, np.searchsorted(np.array(Y), k["t"], side="right") - 1)
    return data

def evaluate(data, a_, b_, d, ex):
    per = []
    for c, (Cn, out, yr) in data.items():
        m = Cn[a_] & Cn[b_]; R, X = out[(d, ex)]; idx = take(m, R, X, 300)
        if len(idx): per.append((c, R[idx], yr[idx]))
    return per

def main():
    res = []
    for tf in (15, 30):
        data = build(tf, COINS); names = list(data["BTC"][0].keys())
        print(f"{tf} min: {len(names)} condiciones → {len(names)*(len(names)-1)//2*2*len(EXITS)} combinaciones", flush=True)
        for a_, b_ in itertools.combinations(names, 2):
            for d in (1, -1):
                for ex in EXITS:
                    per = evaluate(data, a_, b_, d, ex)
                    if not per: continue
                    r = np.concatenate([p[1] for p in per]); y = np.concatenate([p[2] for p in per]); cc = np.concatenate([[p[0]] * len(p[1]) for p in per])
                    y1, y2, y3, y4 = (r[y == i] for i in range(4)); d12 = np.r_[y1, y2]
                    if len(d12) < 150 or len(y1) < 50 or len(y2) < 50: continue   # corto plazo: muchas operaciones
                    if d12.mean() < 0.10 or y1.mean() <= 0 or y2.mean() <= 0: continue
                    if sum(1 for x in COINS if ((cc == x) & (y < 2)).sum() >= 20 and r[(y < 2) & (cc == x)].mean() > 0) < 2: continue
                    res.append(dict(tf=tf, a=a_, b=b_, d=d, ex=ex, n12=len(d12), m12=float(d12.mean()), n3=len(y3), m3=float(y3.mean()) if len(y3) else -9, n4=len(y4), m4=float(y4.mean()) if len(y4) else -9))
        print("  candidatas tras años 1-2:", sum(1 for x in res if x["tf"] == tf), flush=True)
    val = [x for x in res if x["n3"] >= 40 and x["m3"] > 0.05]
    print("Pasan la validación (año 3):", len(val))
    fin = [x for x in val if x["n4"] >= 40 and x["m4"] > 0]
    print("Pasan además el examen final (año 4):", len(fin))
    fin.sort(key=lambda x: -(x["m12"] * x["n12"] + x["m3"] * x["n3"] + x["m4"] * x["n4"]) / (x["n12"] + x["n3"] + x["n4"]))
    # control: 10 monedas que no se usaron
    ctrl = {}
    for tf in (15, 30):
        if any(x["tf"] == tf for x in fin[:30]): ctrl[tf] = build(tf, CTRL)
    for x in fin[:30]:
        per = evaluate(ctrl[x["tf"]], x["a"], x["b"], x["d"], x["ex"]); r = np.concatenate([p[1] for p in per]) if per else np.array([])
        x["ctrl"] = float(r.mean()) if len(r) else None; x["nctrl"] = len(r); x["ctrl_pos"] = sum(1 for p in per if p[1].mean() > 0)
        print(f"{x['tf']:>2}m {'largo' if x['d']>0 else 'corto':<5} {x['ex']} {x['a']} + {x['b']} | años1-2 {x['m12']:+.2f} ({x['n12']}) | año3 {x['m3']:+.2f} ({x['n3']}) | año4 {x['m4']:+.2f} ({x['n4']}) | CONTROL {x['ctrl'] if x['ctrl'] is None else round(x['ctrl'],3):+} ({x['nctrl']}, {x['ctrl_pos']}/10 en positivo)", flush=True)
    if OUT: json.dump({"todas": res, "finales": fin[:30]}, open(OUT, "w"), ensure_ascii=False, indent=1, default=float)

if __name__ == "__main__":
    main()
