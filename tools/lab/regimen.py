"""Viernes 25 dic 2026 — Filtros de régimen y tamaño según volatilidad para K (Ichimoku 4 h, 13 monedas).
¿Mejora K si solo opera cuando el «ambiente» acompaña? Todo con datos conocidos AL ENTRAR (nada del futuro).
Filtros fijados ANTES de mirar (5, con un solo umbral cada uno, para no buscar el mejor a posteriori):
  F1 BTC: a favor de BTC frente a su media de 200 días (largos si BTC > media, cortos si BTC < media).
  F2 Moneda: a favor de la propia moneda frente a su media de 200 días.
  F3 Volatilidad: la volatilidad de la moneda (ATR/precio) NO está en el tercio más alto de su último año.
  F4 Amplitud: largos si más de la mitad de las 13 monedas está sobre su media de 50 días; cortos si menos.
  F5 ADX(14) de la moneda > 20 al entrar (hay tendencia).
Tamaño: V1 riesgo × (volatilidad mediana de BTC del último año / volatilidad de BTC de 30 días), entre 0,5 y 1,5
(Moreira y Muir 2017; Harvey y otros 2018). V2 igual con la volatilidad de la propia moneda.
Aprueba un filtro si lo que QUEDA gana los 4 años en grandes y en control (media > 0, 6+/10) Y lo QUITADO es peor
cada año (si no, solo quita operaciones) Y mejora total/bache de la cartera en R. Uso: python3 regimen.py carpeta"""
import sys, numpy as np
import examen_catalogo as X, catalogo as CAT, estrategias as E
from catalogo import sma
X.D = sys.argv[1] if len(sys.argv) > 1 else "datos_largo"; ALL = X.MAJ + X.CTRL; Y = X.Y
ICH = "Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube"
K = {c: X.load(c, 240) for c in ALL}; AT = {c: E.atr(K[c]) for c in ALL}
B = 6  # velas de 4 h por día

def adx(k, n=14):
    h, l, c = k["h"], k["l"], k["c"]; up = np.diff(h, prepend=h[0]); dn = -np.diff(l, prepend=l[0])
    pdm = np.where((up > dn) & (up > 0), up, 0.); mdm = np.where((dn > up) & (dn > 0), dn, 0.)
    a = E.atr(k, n); pdi = 100 * E.ema(pdm, n) / a; mdi = 100 * E.ema(mdm, n) / a
    dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9); return E.ema(dx, n)
def pct_rank_pasado(x, n):
    """Posición (0-1) del valor actual dentro de las n velas ANTERIORES."""
    o = np.full(len(x), np.nan)
    for i in range(n, len(x)): w = x[i - n:i]; w = w[~np.isnan(w)]; o[i] = (w < x[i]).mean() if len(w) > 50 else np.nan
    return o
def rv(c, n):  # volatilidad realizada anualizada con rendimientos de 4 h
    r = np.diff(np.log(c), prepend=np.log(c[0])); o = np.full(len(c), np.nan)
    for i in range(n, len(c)): o[i] = r[i - n + 1:i + 1].std() * np.sqrt(6 * 365)
    return o

bt = K["BTC"]["t"]; bc = K["BTC"]["c"]; btc_ma = sma(bc, 200 * B)
import os; VD = int(os.environ.get('VOLD', 30)); MD = int(os.environ.get('MEDD', 365))
btc_rv = rv(bc, VD * B); btc_med = np.array([np.nanmedian(btc_rv[max(0, i - MD * B):i]) if i > 60 * B else np.nan for i in range(len(bc))])
above50 = {}
for c in ALL:
    k = K[c]; m = sma(k["c"], 50 * B); a = np.full(len(bt), np.nan); idx = np.searchsorted(k["t"], bt)
    ok = (idx < len(k["t"])) & (k["t"][np.minimum(idx, len(k["t"]) - 1)] == bt); a[ok] = (k["c"] > m)[idx[ok]] * 1.0; a[ok & np.isnan(m[np.minimum(idx, len(m) - 1)])] = np.nan
    above50[c] = a
breadth = np.nanmean(np.array([above50[c] for c in ALL]), 0)

TR = []  # (moneda, t entrada, t salida, dir, r, F1..F5, V1, V2)
for c in ALL:
    k = K[c]; h, l, cl, t = k["h"], k["l"], k["c"], k["t"]; A = AT[c]
    L, S = CAT.C[ICH](k); sg = np.zeros(len(cl), np.int64); sg[np.nan_to_num(L).astype(bool)] = 1; sg[np.nan_to_num(S).astype(bool)] = -1
    ti, rr = X.sim_opp(h, l, cl, A, sg, 2.5)
    ma = sma(cl, 200 * B); vr = pct_rank_pasado(A / cl, 365 * B); ad = adx(k); crv = rv(cl, 30 * B)
    cmed = np.array([np.nanmedian(crv[max(0, i - 365 * B):i]) if i > 60 * B else np.nan for i in range(len(cl))])
    for i, r in zip(ti, rr):
        d = sg[i]; j = np.searchsorted(bt, t[i]); j = min(j, len(bt) - 1)
        ex = i + 1
        while ex < len(cl) - 1 and not ((d > 0 and l[ex] <= cl[i] - 2.5 * A[i]) or (d < 0 and h[ex] >= cl[i] + 2.5 * A[i]) or sg[ex] == -d): ex += 1
        f1 = np.nan if np.isnan(btc_ma[j]) else float((bc[j] > btc_ma[j]) == (d > 0))
        f2 = np.nan if np.isnan(ma[i]) else float((cl[i] > ma[i]) == (d > 0))
        f3 = np.nan if np.isnan(vr[i]) else float(vr[i] < 2 / 3)
        f4 = np.nan if np.isnan(breadth[j]) else float((breadth[j] > 0.5) == (d > 0))
        f5 = float(ad[i] > 20)
        v1 = btc_med[j] / btc_rv[j] if not np.isnan(btc_med[j]) else 1.0
        v2 = cmed[i] / crv[i] if not np.isnan(cmed[i]) else 1.0
        TR.append((c, t[i], t[ex], d, r, f1, f2, f3, f4, f5, v1, v2))
T = np.array([x[1:] for x in TR], float); COIN = np.array([x[0] for x in TR])
ent, sal, dr, R = T[:, 0], T[:, 1], T[:, 2], T[:, 3]; F = T[:, 4:9]; V = T[:, 9:11]
MAJ = np.isin(COIN, X.MAJ); CTL = ~MAJ; yr = np.searchsorted(Y, ent, "right") - 1
# solo operaciones con todos los datos de régimen (el primer año sin media de 200 días queda fuera para todos igual)
base = ~np.isnan(F).any(1)
print(f"K: {len(R)} operaciones; con todos los filtros calculables: {base.sum()} (desde {np.datetime64(int(ent[base].min()), 'ms')})")

def anyos(m): return [R[m & (yr == y)].mean() if (m & (yr == y)).sum() else np.nan for y in range(4)]
def ctl(m): pos = sum(1 for c in X.CTRL if (m & (COIN == c)).sum() and R[m & (COIN == c)].mean() > 0); return (R[m & CTL].mean() if (m & CTL).sum() else np.nan), pos
def curva(w):
    """Cartera en R (sin límite de abiertas): suma por mes de salida, Sharpe anual y total/bache."""
    o = np.argsort(sal); x = (R * w)[o]; eq = np.cumsum(x); dd = (eq - np.maximum.accumulate(np.maximum(eq, 0))).min()
    mes = (sal[o] // (30.44 * 864e5)).astype(int); s = np.bincount(mes - mes.min(), x); s = s[s != 0] if (s != 0).any() else s
    return eq[-1], dd, s.mean() / s.std() * np.sqrt(12)
def fila(nom, m):
    a = anyos(m & MAJ); cm, cp = ctl(m)
    return f"  {nom:<26} {m.sum():>4} ops · grandes {R[m & MAJ].mean():+.2f} años " + " ".join(f"{v:+.2f}" for v in a) + f" | control {cm:+.2f} ({cp}/10)"

print("\nTodas (base común):"); print(fila("K sin filtro", base))
tot0, dd0, sh0 = curva(base * 1.0); print(f"  cartera: total {tot0:+.0f} R, peor bache {dd0:.0f} R, total/bache {tot0 / -dd0:.1f}, Sharpe mensual {sh0:.2f}")
NOM = ["F1 a favor de BTC (200 d)", "F2 a favor moneda (200 d)", "F3 volatilidad no alta", "F4 amplitud a favor", "F5 ADX > 20"]
print("\nFiltros (QUEDAN / se QUITAN):")
res = {}
for f, nom in enumerate(NOM):
    q = base & (F[:, f] == 1); x = base & (F[:, f] == 0)
    print(fila(nom + " quedan", q)); print(fila("      ... se quitan", x))
    tot, dd, sh = curva(q * 1.0); aq = anyos(q & MAJ); ax = anyos(x & MAJ); cm, cp = ctl(q)
    ok = all(v > 0 for v in aq) and cm > 0 and cp >= 6 and all(np.isnan(b) or a > b for a, b in zip(aq, ax)) and tot / -dd > tot0 / -dd0
    res[nom] = ok
    print(f"      cartera con filtro: total {tot:+.0f} R, bache {dd:.0f} R, total/bache {tot / -dd:.1f}, Sharpe {sh:.2f} → {'✅ APRUEBA' if ok else '❌ no'}")
# prueba de suerte del filtro: quitar al azar la misma cantidad de operaciones
rng = np.random.default_rng(7)
print("\nPrueba de suerte (quitar al azar las mismas operaciones, 2.000 veces): ¿cuántas veces sale igual o mejor la media?")
for f, nom in enumerate(NOM):
    q = base & (F[:, f] == 1); nq = q.sum(); real = R[q].mean(); idx = np.where(base)[0]
    sims = np.array([R[rng.choice(idx, nq, replace=False)].mean() for _ in range(2000)]); print(f"  {nom:<26} media {real:+.3f} (todas {R[base].mean():+.3f}) · azar ≥ real: {(sims >= real).mean() * 100:.1f} %")
print("\nTamaño según volatilidad, TODAS las operaciones de K (riesgo × mediana del último año / volatilidad de 30 días, recortado; se reescala a riesgo medio 1):")
todo = np.ones(len(R), bool); t0, d0_, s0 = curva(todo * 1.0)
print(f"  K igual para todas: total {t0:+.0f} R, bache {d0_:.0f} R, total/bache {t0 / -d0_:.1f}, Sharpe {s0:.2f}")
for v, nom in enumerate(["V1 volatilidad de BTC", "V2 volatilidad de la moneda"]):
    for lo, hi in ((0.7, 1.3), (0.5, 1.5), (0.33, 3.0)):
        w = np.clip(V[:, v], lo, hi); w = w / w.mean(); tot, dd, sh = curva(w)
        dy = [(R * w)[MAJ & (yr == y)].sum() - R[MAJ & (yr == y)].sum() for y in range(4)]
        dc = [(R * w)[CTL & (yr == y)].sum() - R[CTL & (yr == y)].sum() for y in range(4)]
        # suerte: mismos pesos repartidos al azar entre las operaciones
        sims = []
        for _ in range(2000):
            wp = rng.permutation(w); a_, b_, c_ = curva(wp); sims.append(a_ / -b_)
        print(f"  {nom:<28} {lo}-{hi}: total {tot:+.0f} R, bache {dd:.0f} R, total/bache {tot / -dd:.1f}, Sharpe {sh:.2f} · azar ≥ real {np.mean(np.array(sims) >= tot / -dd) * 100:.1f} % · +R por año grandes " + " ".join(f"{y:+.0f}" for y in dy) + " · control " + " ".join(f"{y:+.0f}" for y in dc))
print(f"\nAhora: volatilidad de BTC 30 días {btc_rv[-1] * 100:.0f} % anual, mediana del último año {btc_med[-1] * 100:.0f} % → multiplicador V1 {btc_med[-1] / btc_rv[-1]:.2f}")
print("\nResumen:", ", ".join(f"{k}: {'aprueba' if v else 'no'}" for k, v in res.items()))

# --- Prueba más dura de V1: desplazar en el tiempo la serie de volatilidad de BTC (conserva sus rachas) ---
print("\nV1 (0,5-1,5) con la volatilidad de BTC desplazada al azar en el tiempo (2.000 veces, conserva las rachas):")
w_real = np.clip(V[:, 0], 0.5, 1.5); w_real = w_real / w_real.mean(); tr_, dr_, _ = curva(w_real); real = tr_ / -dr_
ratio = btc_med / btc_rv; jj = np.minimum(np.searchsorted(bt, ent), len(bt) - 1); ok = ~np.isnan(ratio); sims = []
validos = np.where(ok)[0]
for _ in range(2000):
    sft = rng.integers(60 * B, len(validos) - 60 * B); rv_ = ratio[validos][(np.searchsorted(validos, jj) + sft) % len(validos)]
    w = np.clip(rv_, 0.5, 1.5); w = w / w.mean(); a_, b_, _ = curva(w); sims.append(a_ / -b_)
sims = np.array(sims); print(f"  real total/bache {real:.1f}; azar mediana {np.median(sims):.1f}; azar ≥ real {np.mean(sims >= real) * 100:.1f} %")
# --- Efecto en % con interés compuesto: K sola al 2 % sin límite, saldo al cerrar ---
def compuesto(w, riesgo=0.02):
    o = np.argsort(sal); bal = pk = 1.; dd = 0.; ab = []
    ev = sorted([(ent[i], 0, i) for i in range(len(R))] + [(sal[i], 1, i) for i in range(len(R))])
    tam = {}
    for t, tipo, i in ev:
        if tipo == 0: tam[i] = bal * riesgo * w[i]
        else: bal += tam[i] * R[i]; pk = max(pk, bal); dd = min(dd, bal / pk - 1)
    return bal, dd
for nom, w in (("K 2 % igual", np.ones(len(R))), ("K 2 % × V1 (0,5-1,5)", w_real)):
    b, d = compuesto(w); print(f"  {nom:<22} 100 € → {b * 100:,.0f} € · peor bache al cerrar {d * 100:.0f} %")
