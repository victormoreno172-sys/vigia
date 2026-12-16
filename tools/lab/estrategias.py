"""Catálogo de estrategias de libros y estudios, convertidas en reglas exactas.
Cada una recibe las velas (dict de arrays numpy: t,o,h,l,c,v, fr=financiación) y un factor de ajuste s
(0,7 / 1 / 1,4 multiplica sus periodos, para comprobar que no depende de un número mágico)
y devuelve (largos, cortos): arrays booleanos con la señal al CIERRE de cada vela."""
import numpy as np

def ema(x, n):
    n = max(2, int(round(n))); k = 2 / (n + 1); o = np.empty_like(x, dtype=float); o[0] = x[0]
    for i in range(1, len(x)): o[i] = x[i] * k + o[i - 1] * (1 - k)
    return o
def sma(x, n):
    n = max(1, int(round(n))); c = np.cumsum(np.insert(x, 0, 0.0)); o = np.full(len(x), np.nan)
    o[n - 1:] = (c[n:] - c[:-n]) / n; return o
def rsi(c, n):
    d = np.diff(c, prepend=c[0]); u = np.maximum(d, 0); w = np.maximum(-d, 0)
    a, b = ema(u, 2 * n - 1), ema(w, 2 * n - 1); return 100 - 100 / (1 + a / np.maximum(b, 1e-12))
def atr(k, n=14):
    h, l, c = k["h"], k["l"], k["c"]; pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); return ema(tr, n)
def rmax(x, n):
    n = max(1, int(round(n))); from numpy.lib.stride_tricks import sliding_window_view as sw
    o = np.full(len(x), np.nan); o[n - 1:] = sw(x, n).max(1); return o
def rmin(x, n):
    n = max(1, int(round(n))); from numpy.lib.stride_tricks import sliding_window_view as sw
    o = np.full(len(x), np.nan); o[n - 1:] = sw(x, n).min(1); return o
def prev(x, k=1):
    o = np.roll(x, k).astype(float); o[:k] = np.nan; return o
def cross_up(a, b): return (a > b) & (prev(a) <= prev(b))
def cross_dn(a, b): return (a < b) & (prev(a) >= prev(b))
def std(x, n):
    n = max(2, int(round(n))); from numpy.lib.stride_tricks import sliding_window_view as sw
    o = np.full(len(x), np.nan); o[n - 1:] = sw(x, n).std(1); return o
def adx(k, n=14):
    h, l = k["h"], k["l"]; up = h - prev(h); dn = prev(l) - l
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(k, n); pdi = 100 * ema(np.nan_to_num(pdm), 2 * n - 1) / a; mdi = 100 * ema(np.nan_to_num(mdm), 2 * n - 1) / a
    dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9); return ema(dx, 2 * n - 1), pdi, mdi
def supertrend(k, n=10, m=3):
    a = atr(k, n); hl = (k["h"] + k["l"]) / 2; c = k["c"]; N = len(c)
    up = hl - m * a; dn = hl + m * a; fu = up.copy(); fd = dn.copy(); d = np.ones(N)
    for i in range(1, N):
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        d[i] = 1 if c[i] > fd[i - 1] else -1 if c[i] < fu[i - 1] else d[i - 1]
    return d

E = {}  # nombre -> (función, plantillas de salida a probar, escuela)
def reg(nombre, escuela, salidas=("T", "M")):
    def deco(f): E[nombre] = (f, salidas, escuela); return f
    return deco

# ---------------- seguir la tendencia ----------------
@reg("Tortugas: ruptura de 20 velas (Donchian)", "Richard Dennis / Curtis Faith", ("T",))
def f(k, s):
    c = k["c"]; return c > prev(rmax(k["h"], 20 * s)), c < prev(rmin(k["l"], 20 * s))
@reg("Tortugas: ruptura de 55 velas", "Richard Dennis / Curtis Faith", ("T",))
def f(k, s):
    c = k["c"]; return cross_up(c, prev(rmax(k["h"], 55 * s))), cross_dn(c, prev(rmin(k["l"], 55 * s)))
@reg("Supertrend (10, 3): cambio de color", "Olivier Seban", ("T",))
def f(k, s):
    d = supertrend(k, int(10 * s), 3); return (d == 1) & (prev(d) == -1), (d == -1) & (prev(d) == 1)
@reg("Ichimoku: precio sale de la nube con Tenkan sobre Kijun", "Goichi Hosoda", ("T",))
def f(k, s):
    h, l, c = k["h"], k["l"], k["c"]
    tk = (rmax(h, 9 * s) + rmin(l, 9 * s)) / 2; kj = (rmax(h, 26 * s) + rmin(l, 26 * s)) / 2
    sa = prev((tk + kj) / 2, int(26 * s)); sb = prev((rmax(h, 52 * s) + rmin(l, 52 * s)) / 2, int(26 * s))
    top = np.fmax(sa, sb); bot = np.fmin(sa, sb)
    return cross_up(c, top) & (tk > kj), cross_dn(c, bot) & (tk < kj)
@reg("Canal de Keltner: cierre fuera (EMA20 ± 2 ATR)", "Chester Keltner / Linda Raschke", ("T",))
def f(k, s):
    c = k["c"]; m = ema(c, 20 * s); a = atr(k); return cross_up(c, m + 2 * a), cross_dn(c, m - 2 * a)
@reg("Momentum de series temporales (rentabilidad de 30 velas cambia de signo)", "Moskowitz, Ooi y Pedersen (2012)", ("T",))
def f(k, s):
    c = k["c"]; r = c / prev(c, int(30 * s)) - 1; return cross_up(r, np.zeros_like(r)), cross_dn(r, np.zeros_like(r))
@reg("ADX > 25 con cruce de +DI/−DI", "J. Welles Wilder", ("T",))
def f(k, s):
    a, p, m = adx(k, int(14 * s)); return cross_up(p, m) & (a > 25), cross_dn(p, m) & (a > 25)
@reg("Parabolic SAR a favor de la EMA200 (aprox. con Supertrend 1,5)", "J. Welles Wilder", ("T",))
def f(k, s):
    d = supertrend(k, int(10 * s), 1.5); e = ema(k["c"], 200); c = k["c"]
    return (d == 1) & (prev(d) == -1) & (c > e), (d == -1) & (prev(d) == 1) & (c < e)
@reg("MACD cruza el cero", "Gerald Appel", ("T",))
def f(k, s):
    c = k["c"]; m = ema(c, 12 * s) - ema(c, 26 * s); z = np.zeros_like(m); return cross_up(m, z), cross_dn(m, z)
@reg("Retroceso a la EMA20 con ADX > 25 («Santo Grial»)", "Linda Raschke", ("T", "M"))
def f(k, s):
    c, h, l = k["c"], k["h"], k["l"]; e = ema(c, 20 * s); a, p, m = adx(k)
    return (a > 25) & (p > m) & (l <= e) & (c > e), (a > 25) & (m > p) & (h >= e) & (c < e)
@reg("Heikin Ashi cambia de color a favor de la EMA50", "Munehisa Homma (velas japonesas)", ("T",))
def f(k, s):
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]; hc = (o + h + l + c) / 4; ho = np.empty_like(c); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    g = hc > ho; e = ema(c, 50 * s); return g & ~prev(g).astype(bool) & (c > e), ~g & prev(g).astype(bool) & (c < e)
@reg("Triple pantalla: tendencia larga + estocástico sobrevendido", "Alexander Elder", ("T", "M"))
def f(k, s):
    c, h, l = k["c"], k["h"], k["l"]; tr = ema(c, 130 * s); slope = tr - prev(tr, 5)
    st = 100 * (c - rmin(l, 14)) / np.maximum(rmax(h, 14) - rmin(l, 14), 1e-9); st = sma(st, 3)
    return (slope > 0) & cross_up(st, np.full_like(st, 20)), (slope < 0) & cross_dn(st, np.full_like(st, 80))

# ---------------- volver a la media ----------------
@reg("RSI-2 por debajo de 10 sobre la media 200", "Larry Connors", ("M", "T"))
def f(k, s):
    c = k["c"]; r = rsi(c, 2); m = sma(c, 200 * s); return (c > m) & (r < 10), (c < m) & (r > 90)
@reg("IBS: cierra en el 15 % bajo de la vela, con tendencia", "Estudios de Internal Bar Strength", ("M", "T"))
def f(k, s):
    c, h, l = k["c"], k["h"], k["l"]; ibs = (c - l) / np.maximum(h - l, 1e-12); m = sma(c, 200 * s)
    return (ibs < 0.15) & (c > m), (ibs > 0.85) & (c < m)
@reg("Vuelta a la VWAP de 24 h (alejado más de 2 ATR)", "Práctica institucional (VWAP)", ("M",))
def f(k, s):
    c, v = k["c"], k["v"]; n = int(k["bpd"] * s); pv = sma(c * v, n) / np.maximum(sma(v, n), 1e-12); a = atr(k)
    return (c < pv - 2 * a) & (c > prev(c)), (c > pv + 2 * a) & (c < prev(c))
@reg("80-20 de Raschke (falsa ruptura tras vela extrema)", "Linda Raschke y Larry Connors", ("M", "T"))
def f(k, s):
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]; rg = np.maximum(h - l, 1e-12)
    bb = (prev(o) - prev(l)) / prev(rg) > 0.8; bc = (prev(c) - prev(l)) / prev(rg) < 0.2
    sb = (prev(o) - prev(l)) / prev(rg) < 0.2; sc = (prev(c) - prev(l)) / prev(rg) > 0.8
    return bb & bc & (l < prev(l)) & (c > prev(l)), sb & sc & (h > prev(h)) & (c < prev(h))
@reg("Bollinger: cierra fuera de la banda y vuelve dentro", "John Bollinger", ("M",))
def f(k, s):
    c = k["c"]; m = sma(c, 20 * s); sd = std(c, 20 * s); lo, hi = m - 2 * sd, m + 2 * sd
    return (prev(c) < prev(lo)) & (c > lo), (prev(c) > prev(hi)) & (c < hi)
@reg("RSI 30/70 a favor de la tendencia (vuelve a cruzar)", "J. Welles Wilder", ("M", "T"))
def f(k, s):
    c = k["c"]; r = rsi(c, int(14 * s)); e = ema(c, 200); return cross_up(r, np.full_like(r, 30)) & (c > e), cross_dn(r, np.full_like(r, 70)) & (c < e)
@reg("Vela de agotamiento (rango > 2,5 ATR) → giro", "Tom DeMark (agotamiento)", ("M",))
def f(k, s):
    o, c, h, l = k["o"], k["c"], k["h"], k["l"]; a = prev(atr(k)); big = (h - l) > 2.5 * a * s
    return big & (c < o) & ((c - l) / np.maximum(h - l, 1e-12) < 0.25), big & (c > o) & ((c - l) / np.maximum(h - l, 1e-12) > 0.75)
@reg("Clímax de volumen (4× la media) en mínimo de 20 velas → giro", "Wyckoff (clímax de venta/compra)", ("M", "T"))
def f(k, s):
    c, h, l, v = k["c"], k["h"], k["l"], k["v"]; vm = prev(sma(v, 50)); cl = v > 4 * vm
    return cl & (l <= rmin(l, 20 * s)) & (c > (h + l) / 2), cl & (h >= rmax(h, 20 * s)) & (c < (h + l) / 2)
@reg("Spring de Wyckoff: perfora el mínimo de 30 velas y cierra dentro", "Richard Wyckoff", ("M", "T"))
def f(k, s):
    c, h, l = k["c"], k["h"], k["l"]; lo = prev(rmin(l, 30 * s)); hi = prev(rmax(h, 30 * s))
    return (l < lo) & (c > lo), (h > hi) & (c < hi)

# ---------------- rupturas de patrón ----------------
@reg("NR7: rompe la vela más estrecha de 7", "Toby Crabel", ("T", "M"))
def f(k, s):
    h, l, c = k["h"], k["l"], k["c"]; rg = h - l; nr = prev(rg) <= prev(rmin(rg, 7))
    return nr & (c > prev(h)), nr & (c < prev(l))
@reg("Vela interior rota a favor de la EMA50", "Price action clásico", ("T",))
def f(k, s):
    h, l, c = k["h"], k["l"], k["c"]; ib = (prev(h) < prev(h, 2)) & (prev(l) > prev(l, 2)); e = ema(c, 50 * s)
    return ib & (c > prev(h)) & (c > e), ib & (c < prev(l)) & (c < e)
@reg("Ruptura del rango de las 4 primeras horas del día (UTC)", "Toby Crabel (opening range)", ("T", "M"))
def f(k, s):
    t, h, l, c = k["t"], k["h"], k["l"], k["c"]; day = (t // 86400000).astype(int); hr = (t // 3600000 % 24).astype(int)
    N = len(c); orh = np.full(N, np.nan); orl = np.full(N, np.nan); cur = None
    for i in range(N):
        if day[i] != cur: cur = day[i]; a, b = -1e18, 1e18
        if hr[i] < 4: a = max(a, h[i]); b = min(b, l[i])
        else: orh[i], orl[i] = a, b
    after = hr >= 4
    return after & cross_up(c, orh), after & cross_dn(c, orl)
@reg("Compresión de Bollinger y ruptura (estrategia C de Vigía)", "John Bollinger", ("T",))
def f(k, s):
    c = k["c"]; e = ema(c, 20); sd = std(c, 20); bw = 4 * sd / e; sq = prev(bw) < prev(rmin(bw, int(121 * s))) * 1.1
    return sq & (c > e + 2 * sd), sq & (c < e - 2 * sd)
@reg("Retroceso en tendencia RSI 40/60 (estrategia D de Vigía)", "Andrew Cardwell (rangos de RSI)", ("T",))
def f(k, s):
    c = k["c"]; e = ema(c, 200 * s); r = rsi(c, 14)
    return (c > e) & (r < 40) & (prev(r) >= 40), (c < e) & (r > 60) & (prev(r) <= 60)
@reg("Vela de impulso (rango > 2 ATR cerrando en el extremo) → continuación", "Momentum de vela", ("T",))
def f(k, s):
    o, c, h, l = k["o"], k["c"], k["h"], k["l"]; a = prev(atr(k)); big = (h - l) > 2 * a * s; pos = (c - l) / np.maximum(h - l, 1e-12)
    return big & (c > o) & (pos > 0.8), big & (c < o) & (pos < 0.2)

# ---------------- propias de cripto ----------------
@reg("Contra la financiación extrema (todos en un lado)", "Estudios de funding en perpetuos", ("M", "T"))
def f(k, s):
    fr = k["fr"]; m = ema(fr, int(24 * s) if k["tf"] == 60 else 6); z = (m - sma(m, 500)) / np.maximum(std(m, 500), 1e-12); c = k["c"]
    return cross_dn(z, np.full_like(z, -2)) & (c > prev(c)), cross_up(z, np.full_like(z, 2)) & (c < prev(c))
@reg("A favor de la financiación (sigue a la masa)", "Estudios de funding en perpetuos", ("T",))
def f(k, s):
    fr = k["fr"]; m = ema(fr, int(24 * s) if k["tf"] == 60 else 6); z = (m - sma(m, 500)) / np.maximum(std(m, 500), 1e-12)
    return cross_up(z, np.full_like(z, 1.5)), cross_dn(z, np.full_like(z, -1.5))
@reg("Fuerza relativa frente a BTC (sube/baja más que Bitcoin en 24 h)", "Momentum transversal (Jegadeesh y Titman)", ("T",))
def f(k, s):
    if k["coin"] == "BTC": z = np.zeros(len(k["c"]), bool); return z, z
    n = int(k["bpd"] * s); rel = (k["c"] / prev(k["c"], n)) / (k["btc"] / prev(k["btc"], n)) - 1
    return cross_up(rel, np.full_like(rel, 0.03)), cross_dn(rel, np.full_like(rel, -0.03))
@reg("Estacionalidad: hora del día con mejor/peor rendimiento", "Estudios de efecto horario en cripto", ("M",))
def f(k, s):
    # se calcula SOLO con la parte de entrenamiento (para no hacer trampa) y se aplica a todo
    t, c = k["t"], k["c"]; hr = (t // 3600000 % 24).astype(int); r = np.r_[np.diff(np.log(c)), 0.0]
    tr = np.arange(len(c)) < k["cut"]; mh = np.array([r[tr & (hr == x)].mean() if (tr & (hr == x)).any() else 0 for x in range(24)])
    best, worst = int(np.argmax(mh)), int(np.argmin(mh)); bh = k["tf"] // 60
    return hr == (best - bh) % 24, hr == (worst - bh) % 24
@reg("Fin de semana: el lunes sigue la dirección del finde", "Estudios de efecto fin de semana en cripto", ("T", "M"))
def f(k, s):
    t, c = k["t"], k["c"]; dow = ((t // 86400000 + 3) % 7).astype(int); hr = (t // 3600000 % 24).astype(int)
    mon0 = (dow == 0) & (hr == 0); wk = c / prev(c, 2 * k["bpd"]) - 1
    return mon0 & (wk > 0.02), mon0 & (wk < -0.02)
