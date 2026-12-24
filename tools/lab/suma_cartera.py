"""¿Una idea que aprueba el examen SUMA a la cartera o repite lo que ya hace K? Y ¿podría aprobar por suerte?
 - Correlación diaria/mensual con K a precio de mercado, peor bache y Sharpe de K sola frente a mezclas con el mismo riesgo total.
 - Prueba de suerte: la misma señal con las fechas desplazadas al azar (mismo desplazamiento en todas las monedas); ¿cuántas veces aprueba?
Uso: python3 suma_cartera.py carpeta_datos_largo ["trozo del nombre:minutos:salida" ...]   (sin candidatas: las del 19 dic)"""
import sys, numpy as np
import examen_catalogo as X, catalogo as CAT, estrategias as E
X.D = sys.argv[1]; ALL = X.MAJ + X.CTRL; Y = X.Y
ICH = "Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube"
ALI = "Alligator de Bill Williams: las tres líneas se abren con el precio fuera"
DON = "Conjunto de canales de Donchian (5-90 días): la mitad de los votos a favor"
CAND = [(ICH, 240, "X"), (ALI, 240, "X"), (ALI, 1440, "L"), (DON, 1440, "L"), (DON, 240, "X")]
if len(sys.argv) > 2: CAND = CAND[:1] + [(next(n for n in CAT.C if q.split(":")[0] in n), int(q.split(":")[1]), q.split(":")[2]) for q in sys.argv[2:]]
K = {(c, tf): X.load(c, tf) for c in ALL for tf in (60, 240, 1440)}; AT = {q: E.atr(K[q]) for q in K}
def senal(name, c, tf):
    L, S = CAT.C[name](K[c, tf]); s = np.zeros(len(L), np.int64); s[np.nan_to_num(L).astype(bool)] = 1; s[np.nan_to_num(S).astype(bool)] = -1; return s
def ops(c, tf, s, ex):
    k = K[c, tf]
    return X.sim_opp(k["h"], k["l"], k["c"], AT[c, tf], s, 2.5) if ex == "X" else X.sim_fixed(k["h"], k["l"], k["c"], AT[c, tf], s, *X.EXITS[ex], {60: 48, 240: 30, 1440: 20}[tf])
def aprueba(R):
    g = [x for c in X.MAJ for x in zip(*R[c])]; y = [[r for t, r in g if Y[i] <= t < Y[i + 1]] for i in range(4)]
    q = [R[c][1] for c in X.CTRL]; return all(len(v) >= 5 and np.mean(v) > 0 for v in y) and np.concatenate(q).mean() > 0 and sum(len(v) > 0 and v.mean() > 0 for v in q) >= 6
d0 = int(min(K[c, 60]["t"][0] for c in ALL) // 864e5); nd = int(max(K[c, 60]["t"][-1] for c in ALL) // 864e5) - d0 + 2
def diaria(tf, ex, sg):
    """R ganada o perdida cada día (cuenta lo latente) sumando las 13 monedas."""
    v = np.zeros(nd); n = 0
    for c in ALL:
        k = K[c, tf]; s = sg[c]; slm = 2.5 if ex == "X" else X.EXITS[ex][0]; tpm = None if ex == "X" else X.EXITS[ex][1]; hold = 10**9 if ex == "X" else {60: 48, 240: 30, 1440: 20}[tf]
        ti, r = ops(c, tf, s, ex); n += len(ti); h, l, cl = k["h"], k["l"], k["c"]
        for i, rr in zip(ti, r):
            d = s[i]; e = cl[i]; sl = AT[c, tf][i] * slm; j = i + 1
            while j < len(cl) - 1:
                if (l[j] <= e - sl if d > 0 else h[j] >= e + sl) or j - i >= hold: break
                if tpm and (h[j] >= e + AT[c, tf][i] * tpm if d > 0 else l[j] <= e - AT[c, tf][i] * tpm): break
                if tpm is None and s[j] == -d: break
                j += 1
            eq = (cl[i + 1:j + 1] - e) * d / sl; eq[-1] = rr
            np.add.at(v, ((k["t"][i + 1:j + 1] + tf * 6e4 - 1) // 864e5).astype(int) - d0, np.diff(np.r_[0, eq]))
    return v[60:], n
def st(lab, v):
    eq = np.cumsum(v); dd = (eq - np.maximum.accumulate(eq)).min(); print(f"  {lab:<44} total {eq[-1]:+6.0f} R · peor bache {dd:6.0f} R · total/bache {eq[-1]/-dd:5.1f} · Sharpe {v.mean()/v.std()*365**.5:.2f} · último año {v[-365:].sum():+.0f} R")
w = lambda v, n: v[:len(v) // n * n].reshape(-1, n).sum(1)
V = {}; SG = {}
print("1) ¿Suma o repite? (13 monedas, a precio de mercado)")
for name, tf, ex in CAND:
    SG[name, tf] = {c: senal(name, c, tf) for c in ALL}; v, n = diaria(tf, ex, SG[name, tf]); V[name, tf, ex] = v
    st(f"{name[:30]} {tf//60} h {ex} ({n})", v)
a = V[CAND[0]]
for q in CAND[1:]:
    b = V[q]; z = b * a.std() / b.std(); print(f"  {q[0][:30]} {q[1]//60} h {q[2]}: correlación con K diaria {np.corrcoef(a, b)[0,1]:.2f} · mensual {np.corrcoef(w(a,30), w(b,30))[0,1]:.2f}"); st("   mitad K + mitad esta (misma oscilación)", (a + z) / 2)
print("2) Prueba de suerte: fechas desplazadas al azar, 300 veces")
rng = np.random.default_rng(19)
for name, tf, ex in CAND:
    ok = 0; real = np.mean(np.concatenate([ops(c, tf, SG[name, tf][c], ex)[1] for c in ALL])); ms = []
    for _ in range(300):
        f = rng.uniform(0.05, 0.95); R = {}
        for c in ALL:
            s = SG[name, tf][c]; ti, r = ops(c, tf, np.roll(s, int(f * len(s))), ex); R[c] = (K[c, tf]["t"][ti], r)
        ok += aprueba(R); ms.append(np.concatenate([R[c][1] for c in ALL]).mean())
    print(f"  {name[:30]} {tf//60} h {ex}: media real {real:+.2f}; al azar {np.mean(ms):+.2f}, la supera el {100*np.mean(np.array(ms) >= real):.1f} % · aprueban por suerte {ok/3:.1f} %", flush=True)
