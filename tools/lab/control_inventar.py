"""Las estrategias que inventar.py valida (años 1-2 y 3), ¿ganan en el año 4 y en las 10 monedas de control?
Se compara con TODAS las combinaciones con la misma dirección, velas y salida (si las validadas no salen mejor, el buscador solo encuentra suerte).
Uso: python3 control_inventar.py carpeta_datos_largo inventar.json"""
import sys, json, itertools, numpy as np
import inventar as V, estrategias as E
V.D = sys.argv[1]; J = json.load(open(sys.argv[2])); CTRL = "XRP,LTC,DOGE,ADA,DOT,NEAR,LINK,AVAX,BCH,XMR".split(",")
val = J["validadas"]; m4 = np.array([x["m4"] for x in val if x["m4"] is not None and x["n4"] >= 10])
print(f"validadas {len(val)}; con 10+ operaciones en el año 4: {len(m4)}; ganan {np.sum(m4 > 0)} ({100*np.mean(m4 > 0):.0f} %), media de medias {m4.mean():+.3f}")
key = lambda x: (x["tf"], x["a"], x["b"], x["dir"], x["salida"]); VS = {key(x): x for x in val}; RES = {}
for tf in (60, 240):
    hold = 48 if tf == 60 else 30; bt = V.load("BTC", tf); btc = dict(zip(bt["t"], bt["c"])); DAT = {}
    for c in CTRL:
        k = V.load(c, tf); b = np.array([btc.get(x, np.nan) for x in k["t"]])
        if np.isnan(b).any(): print("aviso: faltan velas de BTC en", c)
        cn = V.conditions(k, b, k["t"] < V.Y[2]); A = E.atr(k); A = np.where(A > 0, A, np.nan)   # velas planas al principio de NEAR
        DAT[c] = (cn, {(d, ex): V.outcomes(k["h"], k["l"], k["c"], A, d, sl, tp, hold) for d in (1, -1) for ex, (sl, tp) in V.EXITS.items()}, np.searchsorted(np.array(V.Y), k["t"], side="right") - 1)
    for a, b in itertools.combinations(list(DAT["XRP"][0]), 2):
        ms = {c: DAT[c][0][a] & DAT[c][0][b] for c in CTRL}
        for d in (1, -1):
            for ex in V.EXITS:
                R = []; Yy = []; pos = 0
                for c in CTRL:
                    r, x = DAT[c][1][d, ex]; i = V.take(ms[c], r, x, 300)
                    if len(i): R.append(r[i]); Yy.append(DAT[c][2][i]); pos += r[i].mean() > 0
                if not R or sum(map(len, R)) < 60: continue
                r = np.concatenate(R); y = np.concatenate(Yy)
                RES[tf, a, b, "largo" if d > 0 else "corto", ex] = (r.mean(), pos, len(r), [r[y == i].mean() if (y == i).sum() >= 5 else np.nan for i in range(4)])
for tf in (60, 240):
    for d in ("largo", "corto"):
        tot = [v for q, v in RES.items() if q[0] == tf and q[3] == d]; vv = [RES[q] for q in VS if q in RES and q[0] == tf and q[3] == d]
        if vv: print(f"{tf} min {d}: control de las {len(vv)} validadas {np.mean([v[0] for v in vv]):+.3f}, positivas {100*np.mean([v[0] > 0 for v in vv]):.0f} % | todas las combinaciones ({len(tot)}) {np.mean([v[0] for v in tot]):+.3f}, positivas {100*np.mean([v[0] > 0 for v in tot]):.0f} %")
ok = [(q, x, RES[q]) for q, x in VS.items() if q in RES and x["m4"] is not None and x["n4"] >= 5 and x["m4"] > 0 and RES[q][0] > 0 and RES[q][1] >= 6]
print(f"aprueban todo (4 años en grandes + control): {len(ok)} de {len(val)}")
ok.sort(key=lambda z: -min(z[1]["m1"], z[1]["m2"], z[1]["m3"], z[1]["m4"], z[2][0]))
for q, x, r in ok[:20]: print(f"  {q[0]} {q[3]} {q[4]} {q[1]} + {q[2]} | años {x['m1']:+.2f} {x['m2']:+.2f} {x['m3']:+.2f} {x['m4']:+.2f} (n4 {x['n4']}) | control {r[0]:+.2f} ({r[1]}/10, {r[2]}) años " + " ".join(f"{v:+.2f}" for v in r[3]))
