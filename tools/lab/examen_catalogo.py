"""Examen del catálogo grande (catalogo.py): 4 años en BTC/ETH/SOL + 10 monedas de control, velas de 1 h, 4 h y 1 día.
Salidas: T (stop 1,5 ATR / objetivo 3), L (2 / 6), R (1 / 2) y X (sale con la señal contraria, stop 2,5 ATR).
Aprueba si gana en cada uno de los 4 años en las monedas grandes Y en las de control (media > 0 y al menos 6 de 10 en positivo).
Uso: python3 examen_catalogo.py carpeta_datos_largo"""
import json, sys, numpy as np
from numba import njit
import catalogo as CAT, estrategias as E
from examen import agg
D = sys.argv[1] if len(sys.argv) > 1 else "datos_largo"
MAJ = ["BTC", "ETH", "SOL"]; CTRL = "XRP,LTC,DOGE,ADA,DOT,NEAR,LINK,AVAX,BCH,XMR".split(",")
Y = [1667260800e3, 1702771200e3, 1734393600e3, 1765929600e3, 2e12]
EXITS = {"T": (1.5, 3.0), "L": (2.0, 6.0), "R": (1.0, 2.0)}

@njit(cache=True)
def sim_fixed(h, l, c, A, sig, slm, tpm, hold):
    n = len(c); ti = []; rr = []; free = 0
    for i in range(300, n - 1):
        d = sig[i]
        if d == 0 or i < free: continue
        e = c[i]; sl = A[i] * slm; tp = A[i] * tpm; res = np.nan; xf = 0.0005; last = min(n - 1, i + hold); j = i + 1
        while j <= last:
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; xf = 0.0007; break
            if (d > 0 and h[j] >= e + tp) or (d < 0 and l[j] <= e - tp): res = tp; xf = 0.0002; break
            j += 1
        if np.isnan(res): j = last; res = (c[j] - e) * d
        ti.append(i); rr.append((res / e - 0.0002 - xf) / (sl / e)); free = j + 1
    return np.array(ti), np.array(rr)
@njit(cache=True)
def sim_opp(h, l, c, A, sig, slm):
    n = len(c); ti = []; rr = []; free = 0
    for i in range(300, n - 1):
        d = sig[i]
        if d == 0 or i < free: continue
        e = c[i]; sl = A[i] * slm; res = np.nan; xf = 0.0005; j = i + 1
        while j < n:
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; xf = 0.0007; break
            if sig[j] == -d: res = (c[j] - e) * d; break
            j += 1
        if np.isnan(res): j = n - 1; res = (c[j] - e) * d
        ti.append(i); rr.append((res / e - 0.0002 - xf) / (sl / e)); free = j + 1
    return np.array(ti), np.array(rr)

def load(c, tf):
    a = np.array(json.load(open(f"{D}/{c}_1h.json")))
    if tf > 60: a = agg(a, tf)
    return {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}

def run_all():
    rows = []
    for tf in (60, 240, 1440):
        hold = {60: 48, 240: 30, 1440: 20}[tf]
        K = {c: load(c, tf) for c in MAJ + CTRL}; AT = {c: E.atr(K[c]) for c in K}
        for name, fn in CAT.C.items():
            sigs = {}
            for c, k in K.items():
                try: L, S = fn(k)
                except Exception as e: print("ERROR", name, e); L = S = np.zeros(len(k["c"]), bool)
                s = np.zeros(len(k["c"]), np.int64); s[np.nan_to_num(L).astype(bool)] = 1; s[np.nan_to_num(S).astype(bool)] = -1; sigs[c] = s
            for ex in list(EXITS) + ["X"]:
                res = {}
                for c, k in K.items():
                    if ex == "X": ti, r = sim_opp(k["h"], k["l"], k["c"], AT[c], sigs[c], 2.5)
                    else: ti, r = sim_fixed(k["h"], k["l"], k["c"], AT[c], sigs[c], *EXITS[ex], hold)
                    res[c] = (k["t"][ti], r)
                mt = np.concatenate([res[c][0] for c in MAJ]); mr = np.concatenate([res[c][1] for c in MAJ])
                if len(mr) < 40: continue
                ys = [mr[(mt >= Y[i]) & (mt < Y[i + 1])].mean() if ((mt >= Y[i]) & (mt < Y[i + 1])).sum() >= 5 else np.nan for i in range(4)]
                cr = np.concatenate([res[c][1] for c in CTRL]); cpos = sum(1 for c in CTRL if len(res[c][1]) and res[c][1].mean() > 0)
                ct = np.concatenate([res[c][0] for c in CTRL]); cys = [cr[(ct >= Y[i]) & (ct < Y[i + 1])].mean() if ((ct >= Y[i]) & (ct < Y[i + 1])).sum() >= 5 else np.nan for i in range(4)]
                ok = all(y == y and y > 0 for y in ys) and cr.mean() > 0 and cpos >= 6
                rows.append(dict(nombre=name, tf=tf, salida=ex, n=len(mr), media=float(mr.mean()), años=[float(y) for y in ys], ctrl=float(cr.mean()), ctrl_pos=cpos, ctrl_años=[float(y) for y in cys], ok=bool(ok), por_semana=len(mr) / (4.1 * 52)))
        print(f"{tf} min hecho", flush=True)
    return rows

if __name__ == "__main__":
    rows = run_all()
    json.dump(rows, open("/tmp/catalogo.json", "w"), ensure_ascii=False, indent=1)
    print(f"\nProbadas {len(rows)} combinaciones (indicador × velas × salida). Aprueban: {sum(r['ok'] for r in rows)}")
    rows.sort(key=lambda r: (-r["ok"], -(min(r["años"]) if all(y == y for y in r["años"]) else -9)))
    for r in rows[:30]:
        print(("✅ " if r["ok"] else "   ") + f"{r['tf']:>4}m {r['salida']} {r['nombre'][:55]:<55} | grandes {r['media']:+.2f} ({r['n']}, {r['por_semana']:.1f}/sem) años " + " ".join(f"{y:+.2f}" for y in r["años"]) + f" | control {r['ctrl']:+.2f} ({r['ctrl_pos']}/10) años " + " ".join(f"{y:+.2f}" for y in r["ctrl_años"]))
