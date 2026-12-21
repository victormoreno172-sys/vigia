"""Examen a fondo del momentum de series temporales en 4 h (signo de la rentabilidad de N días; sale con la señal contraria, stop 2,5 ATR).
 1) memorias vecinas 2) stops vecinos 3) velas de 4 h que empiezan 1, 2 o 3 h más tarde 4) ejecución real: retraso, deslizamiento y financiación
 5) año a año, largos y cortos 6) dentro de la cartera de la app, a precio de mercado.
Uso: python3 momentum.py carpeta_datos_largo"""
import sys, io, json, contextlib, urllib.request, numpy as np
import ejecucion as J, examen_catalogo as X, estrategias as E
from examen import agg
ALL = J.ALL; Y = X.Y; H1 = J.H1; rng = np.random.default_rng(21)
def senal_m(k, dias):
    c = k["c"]; m = c / E.prev(c, int(round(dias * k["bpd"]))) - 1; z = np.zeros(len(c)); s = np.zeros(len(c), np.int64)
    s[np.nan_to_num(E.cross_up(m, z)).astype(bool)] = 1; s[np.nan_to_num(E.cross_dn(m, z)).astype(bool)] = -1; return s
def linea(lab, T):   # T: moneda -> (tiempos, R, dirección)
    f = lambda cs: [np.concatenate([T[c][1][(T[c][0] >= Y[i]) & (T[c][0] < Y[i + 1])] for c in cs]).mean() for i in range(4)]
    g, q = f(X.MAJ), f(X.CTRL); r = np.concatenate([T[c][1] for c in ALL]); pos = sum(T[c][1].mean() > 0 for c in X.CTRL); cm = np.concatenate([T[c][1] for c in X.CTRL]).mean()
    ok = min(g) > 0 and cm > 0 and pos >= 6
    print(f"  {'✅' if ok else '  '} {lab:<30} {len(r):5d} ops media {r.mean():+.3f} | grandes " + " ".join(f"{v:+.2f}" for v in g) + " | control " + " ".join(f"{v:+.2f}" for v in q) + f" ({pos}/10)", flush=True)
def prueba(K, dias, slm=2.5):
    T = {}
    for c in ALL:
        k = K[c]; s = senal_m(k, dias); ti, r = X.sim_opp(k["h"], k["l"], k["c"], E.atr(k), s, slm); T[c] = (k["t"][ti], r, s[ti])
    return T
K4 = J.H4
print("1) Memoria (días)")
for d in (5, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 24, 28, 35): linea(f"{d} días", prueba(K4, d))
print("2) Stop (ATR), 14 días")
for s in (1.5, 2, 3, 3.5, 5): linea(f"stop {s}", prueba(K4, 14, s))
print("3) Velas de 4 h desplazadas, 14 días")
def desplaza(k, o):
    a = np.c_[k["t"] - o * 3600e3, k["o"], k["h"], k["l"], k["c"], k["v"]]; a = agg(a, 240); return {"t": a[:, 0] + o * 3600e3, "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": 240, "bpd": 6}
for o in (1, 2, 3): linea(f"empiezan {o} h más tarde", prueba({c: desplaza(H1[c], o) for c in ALL}, 14))
import catalogo as CAT
def pk_(K):
    T = {}
    for c in ALL:
        k = K[c]; L, S = CAT.C[J.ICH](k); q = np.where(np.nan_to_num(L).astype(bool), 1, 0); q[np.nan_to_num(S).astype(bool)] = -1; ti, r = X.sim_opp(k["h"], k["l"], k["c"], E.atr(k), q.astype(np.int64), 2.5); T[c] = (k["t"][ti], r)
    return T
for o in (0, 1, 2, 3): linea(f"(K, para comparar) {o} h", pk_({c: desplaza(H1[c], o) for c in ALL}))
def senal_v(k, u=70, m=2.0): v = k["v"]; return ((E.rsi(k["c"], 14) > u) & (v > m * E.prev(E.sma(v, 50)))).astype(np.int64)
def pv(K, u=70, m=2.0, slm=2.0, tpm=6.0, hold=30):
    T = {}
    for c in ALL: k = K[c]; ti, r = X.sim_fixed(k["h"], k["l"], k["c"], E.atr(k), senal_v(k, u, m), slm, tpm, hold); T[c] = (k["t"][ti], r)
    return T
print("3b) RSI > 70 + volumen doble (solo largos, 2/6 ATR, 30 velas) y vecinos")
for u in (65, 70, 75):
    for m in (1.5, 2.0, 2.5): linea(f"RSI>{u} volumen ×{m}", pv(K4, u, m))
for a_, b_, h_ in ((1.5, 4.5, 30), (2.5, 7.5, 30), (2, 8, 30), (2, 4, 30), (2, 6, 20), (2, 6, 45)): linea(f"salida {a_}/{b_}, {h_} velas", pv(K4, slm=a_, tpm=b_, hold=h_))
for o in (1, 2, 3): linea(f"velas {o} h más tarde", pv({c: desplaza(H1[c], o) for c in ALL}))
T = prueba(K4, 14); print("5) Largos y cortos")
for d, n in ((1, "largos"), (-1, "cortos")): linea(n, {c: tuple(v[T[c][2] == d] for v in T[c]) for c in ALL})
print("4) Ejecución real (velas de 1 h)")
for c in ALL: J.SG[c, "M"] = senal_m(K4[c], 14).astype(int)
J.res("ideal", J.todo(name="M", modo="ideal")[0])
for dl in (0, 1): J.res(f"app, tarda {dl} h", *J.todo(name="M", delay=dl))
for dl, sl in ((0, .0005), (1, .0005), (4, .0005), (8, .0005), (1, .001), (1, .002)): J.res(f"mercado, tarda {dl} h, desliz. {sl*100:.2f} %", *J.todo(name="M", modo="mercado", delay=dl, slip=sl))
R = {}
for c in ALL:
    r = json.load(urllib.request.urlopen(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_{'XBT' if c == 'BTC' else c}USD", timeout=60))["rates"]
    R[c] = {float(np.datetime64(x["timestamp"][:-1], "ms").astype(np.int64)): x["relativeFundingRate"] for x in r}
Y0 = max(min(v) for v in R.values()); O = [x for x in J.todo(name="M", modo="ideal", rates=R)[0] if x["t"] >= Y0]
print(f"  financiación último año: {len(O)} ops, {np.mean([x['r'] for x in O]):+.3f} → {np.mean([x['rf'] for x in O]):+.3f}")
print("6) En la cartera de la app, a precio de mercado (G/H/I al 2 %, sin límite de abiertas)")
with contextlib.redirect_stdout(io.StringIO()): exec(open("cartera_real.py").read())
BASE = list(CAM)
def camino(sid, c, k, sen, ops, slm):   # mismas cuentas que cartera_real
    dd_ = dict(zip(k["t"], sen))
    for a, b, r in ops:
        e, at = DAT[c, 240][a]; q = H1c[c]; t0 = a + 240 * 6e4; t1 = b + 240 * 6e4; g = np.arange(int(t0 // 864e5) + 1, int(np.ceil(t1 / 864e5))); ix = np.clip(np.searchsorted(q["t"], g * 864e5) - 1, 0, len(q["c"]) - 1)
        BASE.append((t0, t1, r, sid, c, dict(zip(g.tolist(), ((q["c"][ix] - e) * dd_[a] / (at * slm)).tolist()))))
for c in H1c:
    k = K_(c, 240)
    for dias in (14, 21): s = senal_m(k, dias); camino(f"M{dias}", c, k, s, tr_opp(k, s), 2.5)
    v = senal_v(k); camino("V", c, k, v, tr_fix(k, v > 0, None, 2, 6, 30), 2)
CAM = BASE; CF = [("K 0,5 (propuesta)", 2, .5, 0, 0, 0), ("M14 0,5 en vez de K", 2, 0, .5, 0, 0), ("K 0,25 + M14 0,25", 2, .25, .25, 0, 0), ("K 0,25 + M21 0,25", 2, .25, 0, .25, 0), ("K 0,5 + M14 0,25", 2, .5, .25, 0, 0), ("K 0,5 + V 0,25", 2, .5, 0, 0, .25), ("K 0,25 + V 0,25", 2, .25, 0, 0, .25),
      ("sin GHI: K 0,5", 0, .5, 0, 0, 0), ("sin GHI: M14 0,5", 0, 0, .5, 0, 0), ("sin GHI: K 0,25 + M14 0,25", 0, .25, .25, 0, 0), ("sin GHI: K 0,25 + M21 0,25", 0, .25, 0, .25, 0), ("sin GHI: K 0,25 + V 0,25", 0, .25, 0, 0, .25)]
for lab, g_, k_, m_, m2, v_ in CF:
    rk = {"G": g_ / 100, "H": g_ / 100, "I": g_ / 100, "K": k_ / 100, "M14": m_ / 100, "M21": m2 / 100, "V": v_ / 100}; a = mtm(rk, 99); b = mtm(rk, 99, Y1); print(f"  {lab:<28} 4 años ×{1+a[0]/100:6.1f} bache {a[1]:6.1f} % | último año {b[0]:+5.0f} % bache {b[1]:6.1f} %", flush=True)
print("7) ¿La mejora de la mezcla sobre K es demostrable? (R diarias, bloques de 30 días al azar, 5.000 veces)")
def dia(sid):
    d0 = int(min(x[0] for x in BASE) // 864e5); v = np.zeros(int(max(x[1] for x in BASE) // 864e5) - d0 + 3)
    for x in BASE:
        if x[3] != sid: continue
        ant = 0.0
        for d in sorted(x[5]): v[d - d0] += x[5][d] - ant; ant = x[5][d]
        v[int(np.ceil(x[1] / 864e5)) - d0] += x[2] - ant
    return v   # sin recortar: las primeras 300 velas ya no operan
VK = dia("K"); VI = dia("I"); sh = lambda v: v.mean(-1) / v.std(-1) * 365 ** .5
for sid in ("M14", "M21", "V"):
    q = dia(sid); mez = VK / VK.std() + q / q.std(); n = len(VK); nb = n // 30 + 1; D_ = []
    for _ in range(5000): ix = (rng.integers(0, n, nb)[:, None] + np.arange(30)).ravel()[:n] % n; D_.append(sh(mez[ix]) - sh(VK[ix]))
    print(f"  K {sh(VK):.2f} · {sid} {sh(q):.2f} · mezcla {sh(mez):.2f} · correlación con K {np.corrcoef(VK, q)[0,1]:.2f}, con I {np.corrcoef(VI, q)[0,1]:.2f} · diferencia {sh(mez)-sh(VK):+.2f} (90 %: {np.percentile(D_,5):+.2f} a {np.percentile(D_,95):+.2f}; peor que K el {100*np.mean(np.array(D_)<=0):.0f} %)")
