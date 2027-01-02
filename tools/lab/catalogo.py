"""Catálogo grande de indicadores y estrategias populares (libros, TradingView, estudios) con sus señales clásicas.
Cada función recibe velas k (t,o,h,l,c,v) y devuelve (largos, cortos) al cierre de la vela."""
import numpy as np
import estrategias as E
ema, sma, rsi, atr, prev, cu, cd, rmax, rmin, std = E.ema, E.sma, E.rsi, E.atr, E.prev, E.cross_up, E.cross_dn, E.rmax, E.rmin, E.std
def lvl(x, v): return np.full_like(x, v, dtype=float)
def wma(x, n):
    n = int(n); w = np.arange(1, n + 1, dtype=float); o = np.full(len(x), np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    if len(x) >= n: o[n - 1:] = sw(np.nan_to_num(x), n) @ w / w.sum()
    return o
def hull(x, n): return wma(2 * wma(x, n // 2) - wma(x, n), int(np.sqrt(n)))
def kama(c, n=10, f=2, s=30):
    o = np.copy(c).astype(float); fc, sc = 2 / (f + 1), 2 / (s + 1)
    for i in range(n, len(c)):
        ch = abs(c[i] - c[i - n]); vo = np.sum(np.abs(np.diff(c[i - n:i + 1]))); er = ch / vo if vo > 0 else 0
        o[i] = o[i - 1] + (er * (fc - sc) + sc) ** 2 * (c[i] - o[i - 1])
    return o
def stoch(k, n=14, s=3):
    lo, hi = rmin(k["l"], n), rmax(k["h"], n); kk = 100 * (k["c"] - lo) / np.maximum(hi - lo, 1e-12); return sma(kk, s), sma(sma(kk, s), 3)
def cci(k, n=20):
    tp = (k["h"] + k["l"] + k["c"]) / 3; m = sma(tp, n)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    md = np.full(len(tp), np.nan); w = sw(tp, n); md[n - 1:] = np.mean(np.abs(w - w.mean(1, keepdims=True)), 1)
    return (tp - m) / (0.015 * np.maximum(md, 1e-12))
def mfi(k, n=14):
    tp = (k["h"] + k["l"] + k["c"]) / 3; mf = tp * k["v"]; up = np.where(tp > prev(tp), mf, 0); dn = np.where(tp < prev(tp), mf, 0)
    return 100 - 100 / (1 + sma(up, n) / np.maximum(sma(dn, n), 1e-12))
def obv(k): return np.cumsum(np.sign(np.diff(k["c"], prepend=k["c"][0])) * k["v"])
def cmf(k, n=20):
    mfm = ((k["c"] - k["l"]) - (k["h"] - k["c"])) / np.maximum(k["h"] - k["l"], 1e-12); return sma(mfm * k["v"], n) / np.maximum(sma(k["v"], n), 1e-12)
def macd(c, f=12, s=26, g=9): m = ema(c, f) - ema(c, s); sg = ema(m, g); return m, sg, m - sg
def aroon(k, n=25):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    up = np.full(len(k["c"]), np.nan); dn = up.copy()
    up[n:] = 100 * sw(k["h"], n + 1).argmax(1) / n; dn[n:] = 100 * sw(k["l"], n + 1).argmin(1) / n; return up, dn
def vortex(k, n=14):
    vp = np.abs(k["h"] - prev(k["l"])); vm = np.abs(k["l"] - prev(k["h"])); tr = np.maximum(k["h"] - k["l"], np.maximum(np.abs(k["h"] - prev(k["c"])), np.abs(k["l"] - prev(k["c"]))))
    s = lambda x: sma(np.nan_to_num(x), n) * n; return s(vp) / s(tr), s(vm) / s(tr)
def wavetrend(k, n1=10, n2=21):
    ap = (k["h"] + k["l"] + k["c"]) / 3; esa = ema(ap, n1); d = ema(np.abs(ap - esa), n1); ci = (ap - esa) / (0.015 * np.maximum(d, 1e-12)); w1 = ema(ci, n2); return w1, sma(w1, 4)
def fisher(k, n=10):
    hl = (k["h"] + k["l"]) / 2; lo, hi = rmin(hl, n), rmax(hl, n); v = np.zeros(len(hl)); f = np.zeros(len(hl))
    for i in range(n, len(hl)):
        x = 0.66 * ((hl[i] - lo[i]) / max(hi[i] - lo[i], 1e-12) - 0.5) + 0.67 * v[i - 1]; x = min(max(x, -0.999), 0.999); v[i] = x
        f[i] = 0.5 * np.log((1 + x) / (1 - x)) + 0.5 * f[i - 1]
    return f, prev(f)
def laguerre(c, g=0.5):
    L0 = L1 = L2 = L3 = 0.0; o = np.zeros(len(c))
    for i in range(len(c)):
        a0 = L0; a1 = L1; a2 = L2
        L0 = (1 - g) * c[i] + g * L0; L1 = -g * L0 + a0 + g * L1; L2 = -g * L1 + a1 + g * L2; L3 = -g * L2 + a2 + g * L3
        cu_ = max(L0 - L1, 0) + max(L1 - L2, 0) + max(L2 - L3, 0); cd_ = max(L1 - L0, 0) + max(L2 - L1, 0) + max(L3 - L2, 0)
        o[i] = cu_ / (cu_ + cd_) if cu_ + cd_ else 0.5
    return o
def psar(k, a0=0.02, am=0.2):
    h, l = k["h"], k["l"]; n = len(h); s = np.zeros(n); up = True; ep = h[0]; af = a0; s[0] = l[0]
    for i in range(1, n):
        s[i] = s[i - 1] + af * (ep - s[i - 1])
        if up:
            s[i] = min(s[i], l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < s[i]: up = False; s[i] = ep; ep = l[i]; af = a0
            elif h[i] > ep: ep = h[i]; af = min(af + a0, am)
        else:
            s[i] = max(s[i], h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > s[i]: up = True; s[i] = ep; ep = h[i]; af = a0
            elif l[i] < ep: ep = l[i]; af = min(af + a0, am)
    return s
def connors_rsi(c):
    st = np.zeros(len(c))
    for i in range(1, len(c)):
        st[i] = (st[i - 1] + 1 if st[i - 1] >= 0 else 1) if c[i] > c[i - 1] else ((st[i - 1] - 1 if st[i - 1] <= 0 else -1) if c[i] < c[i - 1] else 0)
    r = np.r_[0, np.diff(c) / c[:-1]]
    from numpy.lib.stride_tricks import sliding_window_view as sw
    pr = np.full(len(c), 50.0); w = sw(r, 101); pr[100:] = 100 * (w[:, :-1] < w[:, -1:]).mean(1)
    return (rsi(c, 3) + rsi(st, 2) + pr) / 3
def squeeze(k):
    c = k["c"]; m = sma(c, 20); sd = std(c, 20); a = atr(k, 20); ins = (m + 2 * sd < m + 1.5 * a) & (m - 2 * sd > m - 1.5 * a)
    mid = (rmax(k["h"], 20) + rmin(k["l"], 20)) / 2; val = c - (mid + m) / 2; return ins, val
def stc(c, f=23, s=50, n=10):
    m = ema(c, f) - ema(c, s)
    def st(x):
        lo, hi = rmin(x, n), rmax(x, n); return ema(100 * (x - lo) / np.maximum(hi - lo, 1e-12), 3)
    return st(st(m))
C = {}
def reg(n):
    def d(f): C[n] = f; return f
    return d
# ---- tendencia
for a, b in ((10, 30), (20, 50), (50, 200)):
    C[f"Cruce de medias simples {a}/{b}"] = (lambda a, b: lambda k: (cu(sma(k["c"], a), sma(k["c"], b)), cd(sma(k["c"], a), sma(k["c"], b))))(a, b)
    C[f"Cruce de medias exponenciales {a}/{b}"] = (lambda a, b: lambda k: (cu(ema(k["c"], a), ema(k["c"], b)), cd(ema(k["c"], a), ema(k["c"], b))))(a, b)
@reg("Tres medias alineadas (8>21>55 al empezar)")
def f(k):
    c = k["c"]; a, b, d = ema(c, 8), ema(c, 21), ema(c, 55); up = (a > b) & (b > d); dn = (a < b) & (b < d); return up & ~prev(up).astype(bool), dn & ~prev(dn).astype(bool)
@reg("Hull MA 55 cambia de pendiente")
def f(k): h = hull(k["c"], 55); s = h - prev(h); return cu(s, lvl(s, 0)), cd(s, lvl(s, 0))
@reg("KAMA de Kaufman: el precio la cruza")
def f(k): m = kama(k["c"]); return cu(k["c"], m), cd(k["c"], m)
@reg("Parabolic SAR (Wilder) cambia de lado")
def f(k): s = psar(k); return cu(k["c"], s), cd(k["c"], s)
@reg("Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube")
def f(k):
    h, l, c = k["h"], k["l"], k["c"]; tk = (rmax(h, 9) + rmin(l, 9)) / 2; kj = (rmax(h, 26) + rmin(l, 26)) / 2
    sa = prev((tk + kj) / 2, 26); sb = prev((rmax(h, 52) + rmin(l, 52)) / 2, 26)
    return cu(tk, kj) & (c > np.fmax(sa, sb)), cd(tk, kj) & (c < np.fmin(sa, sb))
@reg("Aroon 25: cruce arriba/abajo")
def f(k): u, d = aroon(k); return cu(u, d) & (u > 70), cd(u, d) & (d > 70)
@reg("Vortex 14: cruce VI+/VI−")
def f(k): p, m = vortex(k); return cu(p, m), cd(p, m)
@reg("MACD cruza su señal (lado de la tendencia)")
def f(k): m, s, _ = macd(k["c"]); return cu(m, s) & (m < 0), cd(m, s) & (m > 0)
@reg("MACD lento (24/52/18) cruza su señal")
def f(k): m, s, _ = macd(k["c"], 24, 52, 18); return cu(m, s), cd(m, s)
@reg("TRIX 15 cruza el cero")
def f(k): t = ema(ema(ema(k["c"], 15), 15), 15); r = t / prev(t) - 1; return cu(r, lvl(r, 0)), cd(r, lvl(r, 0))
@reg("Schaff Trend Cycle sale de 25/75")
def f(k): s = stc(k["c"]); return cu(s, lvl(s, 25)), cd(s, lvl(s, 75))
@reg("Impulso de Elder (EMA13 y MACD-hist suben a la vez, nuevo)")
def f(k):
    c = k["c"]; e = ema(c, 13); _, _, hst = macd(c); up = (e > prev(e)) & (hst > prev(hst)); dn = (e < prev(e)) & (hst < prev(hst))
    return up & ~prev(up).astype(bool), dn & ~prev(dn).astype(bool)
@reg("Pendiente de regresión de 50 velas cambia de signo")
def f(k):
    c = k["c"]; n = 50; x = np.arange(n) - (n - 1) / 2
    from numpy.lib.stride_tricks import sliding_window_view as sw
    sl = np.full(len(c), np.nan); sl[n - 1:] = sw(c, n) @ x / (x @ x); return cu(sl, lvl(sl, 0)), cd(sl, lvl(sl, 0))
for d_ in (7, 14, 28, 56):
    C[f"Momentum de series temporales {d_} días (signo de la rentabilidad)"] = (lambda d_: lambda k: (cu(k["c"] / prev(k["c"], d_ * k["bpd"]) - 1, np.zeros(len(k["c"]))), cd(k["c"] / prev(k["c"], d_ * k["bpd"]) - 1, np.zeros(len(k["c"])))))(d_)
@reg("Voto de 10 indicadores de tendencia (≥8 de acuerdo, estilo CTREND)")
def f(k):
    c, h, l = k["c"], k["h"], k["l"]; m, s, _ = macd(c); u, d = aroon(k); p, mm = vortex(k); sar = psar(k)
    votes = [np.sign(ema(c, 20) - ema(c, 50)), np.sign(sma(c, 50) - sma(c, 200)), np.sign(c - ema(c, 100)), np.sign(m - s), np.sign(m),
             np.sign(u - d), np.sign(p - mm), np.sign(c - sar), np.sign(c / prev(c, 14 * k["bpd"]) - 1), np.sign(hull(c, 55) - prev(hull(c, 55)))]
    v = np.nansum(votes, 0); return cu(v, lvl(v, 5.5)), cd(v, lvl(v, -5.5))
# ---- osciladores
@reg("RSI cruza 50")
def f(k): r = rsi(k["c"], 14); return cu(r, lvl(r, 50)), cd(r, lvl(r, 50))
@reg("RSI sale de 30/70 (vuelta)")
def f(k): r = rsi(k["c"], 14); return cu(r, lvl(r, 30)), cd(r, lvl(r, 70))
@reg("Estocástico 14,3: cruce en zona 20/80")
def f(k): a, b = stoch(k); return cu(a, b) & (a < 20), cd(a, b) & (a > 80)
@reg("RSI estocástico: cruce en zona 20/80")
def f(k):
    r = rsi(k["c"], 14); lo, hi = rmin(r, 14), rmax(r, 14); s = sma(100 * (r - lo) / np.maximum(hi - lo, 1e-12), 3); d = sma(s, 3)
    return cu(s, d) & (s < 20), cd(s, d) & (s > 80)
@reg("Williams %R sale de −80/−20")
def f(k): lo, hi = rmin(k["l"], 14), rmax(k["h"], 14); w = -100 * (hi - k["c"]) / np.maximum(hi - lo, 1e-12); return cu(w, lvl(w, -80)), cd(w, lvl(w, -20))
@reg("CCI 20 cruza ±100 (ruptura)")
def f(k): x = cci(k); return cu(x, lvl(x, 100)), cd(x, lvl(x, -100))
@reg("CCI 20 vuelve de ±100 (reversión)")
def f(k): x = cci(k); return cu(x, lvl(x, -100)), cd(x, lvl(x, 100))
@reg("MFI sale de 20/80")
def f(k): x = mfi(k); return cu(x, lvl(x, 20)), cd(x, lvl(x, 80))
@reg("Oscilador Último (Williams) sale de 30/70")
def f(k):
    c, h, l = k["c"], k["h"], k["l"]; bp = c - np.fmin(l, prev(c)); tr = np.fmax(h, prev(c)) - np.fmin(l, prev(c))
    av = lambda n: sma(np.nan_to_num(bp), n) / np.maximum(sma(np.nan_to_num(tr), n), 1e-12); uo = 100 * (4 * av(7) + 2 * av(14) + av(28)) / 7
    return cu(uo, lvl(uo, 30)), cd(uo, lvl(uo, 70))
@reg("Awesome Oscillator cruza el cero")
def f(k): m = (k["h"] + k["l"]) / 2; ao = sma(m, 5) - sma(m, 34); return cu(ao, lvl(ao, 0)), cd(ao, lvl(ao, 0))
@reg("Transformada de Fisher cruza su señal en extremos")
def f(k): a, b = fisher(k); return cu(a, b) & (a < -1.5), cd(a, b) & (a > 1.5)
@reg("Connors RSI por debajo de 10 / encima de 90")
def f(k): x = connors_rsi(k["c"]); return cu(x, lvl(x, 10)), cd(x, lvl(x, 90))
@reg("RSI de Laguerre sale de 0,2/0,8")
def f(k): x = laguerre(k["c"]); return cu(x, lvl(x, 0.2)), cd(x, lvl(x, 0.8))
@reg("WaveTrend (LazyBear): cruce en sobreventa/sobrecompra")
def f(k): a, b = wavetrend(k); return cu(a, b) & (a < -60), cd(a, b) & (a > 60)
@reg("Squeeze Momentum (LazyBear): sale de la compresión")
def f(k): ins, val = squeeze(k); rel = prev(ins).astype(bool) & ~ins; return rel & (val > 0), rel & (val < 0)
@reg("Bollinger %B extremo y vuelta")
def f(k): c = k["c"]; m = sma(c, 20); sd = std(c, 20); b = (c - m + 2 * sd) / np.maximum(4 * sd, 1e-12); return cu(b, lvl(b, 0)), cd(b, lvl(b, 1))
@reg("Z-score de 50 velas por debajo de −2 / encima de +2 (vuelta)")
def f(k): c = k["c"]; z = (c - sma(c, 50)) / np.maximum(std(c, 50), 1e-12); return cu(z, lvl(z, -2)), cd(z, lvl(z, 2))
# ---- volumen
@reg("OBV hace máximo de 20 con el precio")
def f(k): o = obv(k); c = k["c"]; return (o > prev(rmax(o, 20))) & (c > prev(rmax(c, 20))), (o < prev(rmin(o, 20))) & (c < prev(rmin(c, 20)))
@reg("Chaikin Money Flow cruza ±0,05")
def f(k): x = cmf(k); return cu(x, lvl(x, 0.05)), cd(x, lvl(x, -0.05))
@reg("Índice de fuerza de Elder (EMA13) cruza el cero con tendencia")
def f(k): c = k["c"]; fi = ema((c - prev(c)) * k["v"], 13); e = ema(c, 50); return cu(fi, lvl(fi, 0)) & (c > e), cd(fi, lvl(fi, 0)) & (c < e)
@reg("VWAP de 24 h: cruce")
def f(k): n = k["bpd"]; vw = sma(k["c"] * k["v"], n) / np.maximum(sma(k["v"], n), 1e-12); return cu(k["c"], vw), cd(k["c"], vw)
# ---- patrones de velas y niveles
@reg("Puntos pivote clásicos: rompe R1/S1 del día anterior")
def f(k):
    t, h, l, c = k["t"], k["h"], k["l"], k["c"]; day = (t // 86400000).astype(np.int64); n = len(c); R1 = np.full(n, np.nan); S1 = R1.copy(); cur = -1; dh = dl = dc = np.nan; P = r1 = s1 = np.nan
    for i in range(n):
        if day[i] != cur:
            if cur != -1: P = (dh + dl + dc) / 3; r1 = 2 * P - dl; s1 = 2 * P - dh
            cur = day[i]; dh, dl = h[i], l[i]
        dh = max(dh, h[i]); dl = min(dl, l[i]); dc = c[i]; R1[i], S1[i] = r1, s1
    return cu(c, R1), cd(c, S1)
@reg("Retroceso de Fibonacci 61,8 % en tendencia")
def f(k):
    c, h, l = k["c"], k["h"], k["l"]; hi, lo = rmax(h, 50), rmin(l, 50); e = ema(c, 200); f6 = hi - 0.618 * (hi - lo); f6s = lo + 0.618 * (hi - lo)
    return (c > e) & (l <= f6) & (c > f6), (c < e) & (h >= f6s) & (c < f6s)
@reg("Tres soldados blancos / tres cuervos negros")
def f(k):
    o, c = k["o"], k["c"]; g = c > o; r = c < o; up = g & prev(g).astype(bool) & prev(g, 2).astype(bool) & (c > prev(c)) & (prev(c) > prev(c, 2)); dn = r & prev(r).astype(bool) & prev(r, 2).astype(bool) & (c < prev(c)) & (prev(c) < prev(c, 2))
    return up, dn
@reg("Estrella de la mañana / de la tarde")
def f(k):
    o, c = k["o"], k["c"]; b = np.abs(c - o); big = b > sma(b, 20)
    up = prev(big).astype(bool) & (prev(c) < prev(o)) & (prev(b) * 0.5 > b * 0) & (prev(b, 1) > 0) & (np.abs(prev(c) - prev(o)) > 0) & (prev(np.abs(c - o), 1) > 0) & (prev(np.abs(c - o)) < sma(b, 20) * 0.5) & (c > o) & (c > (prev(o, 2) + prev(c, 2)) / 2)
    dn = (prev(np.abs(c - o)) < sma(b, 20) * 0.5) & (prev(c, 2) > prev(o, 2)) & (c < o) & (c < (prev(o, 2) + prev(c, 2)) / 2)
    up = (prev(np.abs(c - o)) < sma(b, 20) * 0.5) & (prev(c, 2) < prev(o, 2)) & (c > o) & (c > (prev(o, 2) + prev(c, 2)) / 2)
    return up, dn
@reg("Vela envolvente exterior en extremo de 20 velas")
def f(k):
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]; out = (h > prev(h)) & (l < prev(l))
    return out & (c > prev(h)) & (prev(l) <= prev(rmin(l, 20))), out & (c < prev(l)) & (prev(h) >= prev(rmax(h, 20)))
@reg("Apertura semanal: rompe el máximo/mínimo de la semana pasada")
def f(k):
    t, h, l, c = k["t"], k["h"], k["l"], k["c"]; wk = ((t // 86400000 + 3) // 7).astype(np.int64); n = len(c); PH = np.full(n, np.nan); PL = PH.copy(); cur = -1; wh = wl = ph = pl = np.nan
    for i in range(n):
        if wk[i] != cur:
            if cur != -1: ph, pl = wh, wl
            cur = wk[i]; wh, wl = h[i], l[i]
        wh = max(wh, h[i]); wl = min(wl, l[i]); PH[i], PL[i] = ph, pl
    return cu(c, PH), cd(c, PL)
# --- 17 dic 2026: tres ideas nuevas (Wilder 1978, Keltner/Raschke, Valcu 2004) ---
@reg("DMI de Wilder: +DI cruza −DI con ADX > 20")
def f(k):
    h, l, c = k["h"], k["l"], k["c"]; up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0); a = atr(k, 14)
    def w(x, n=14):
        o = np.zeros(len(x)); al = 1 / n
        for i in range(1, len(x)): o[i] = o[i - 1] + al * (x[i] - o[i - 1])
        return o
    pdi = 100 * w(pdm) / a; mdi = 100 * w(mdm) / a; dx = 100 * np.abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-12); ax = w(np.nan_to_num(dx))
    return cu(pdi, mdi) & (ax > 20), cd(pdi, mdi) & (ax > 20)
@reg("Canal de Keltner (EMA 20 ± 2 ATR): cierre fuera del canal")
def f(k):
    c = k["c"]; e = ema(c, 20); a = atr(k, 20); return cu(c, e + 2 * a), cd(c, e - 2 * a)
@reg("Heikin-Ashi: 2 velas del nuevo color sin mecha en contra tras cambio")
def f(k):
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]; hc = (o + h + l + c) / 4; ho = np.zeros(len(c)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    hh = np.maximum(h, np.maximum(ho, hc)); hl = np.minimum(l, np.minimum(ho, hc)); g = hc > ho; r = hc < ho
    gn = g & (np.abs(np.minimum(ho, hc) - hl) < 1e-12 * c + 1e-9 * c); rn = r & (np.abs(hh - np.maximum(ho, hc)) < 1e-9 * c)
    pg, pr = prev(g.astype(float)).astype(bool), prev(r.astype(float)).astype(bool); p2g, p2r = prev(g.astype(float), 2).astype(bool), prev(r.astype(float), 2).astype(bool)
    return gn & pg & p2r, rn & pr & p2g
# --- 19 dic 2026: tres ideas nuevas (Zarattini, Pagani y Barbon 2025; Bill Williams 1995; retroceso dentro de la tendencia de K) ---
def donchian_voto(k, dias=(5, 10, 20, 30, 60, 90)):
    """Media de posiciones (+1/0/−1) de varios canales de Donchian: entra al cerrar fuera del canal anterior y sale al perder la mitad del canal."""
    h, l, c = k["h"], k["l"], k["c"]; tot = np.zeros(len(c))
    for d in dias:
        n = max(2, int(round(d * k["bpd"]))); hi = prev(rmax(h, n)); lo = prev(rmin(l, n)); mid = (hi + lo) / 2; p = 0
        for i in range(len(c)):
            if c[i] > hi[i]: p = 1
            elif c[i] < lo[i]: p = -1
            elif (p > 0 and c[i] < mid[i]) or (p < 0 and c[i] > mid[i]): p = 0
            tot[i] += p
    return tot / len(dias)
@reg("Conjunto de canales de Donchian (5-90 días): la mitad de los votos a favor")
def f(k): v = donchian_voto(k); return cu(v, lvl(v, 0.49)), cd(v, lvl(v, -0.49))
def alligator(k, s=1.0):
    m = (k["h"] + k["l"]) / 2; sm = lambda n: ema(m, 2 * n - 1)   # media suavizada de Wilder; el desplazamiento usa solo valores pasados
    r = lambda n: max(1, int(round(n * s))); J, T, L = prev(sm(r(13)), r(8)), prev(sm(r(8)), r(5)), prev(sm(r(5)), r(3)); c = k["c"]
    up = (L > T) & (T > J) & (c > L); dn = (L < T) & (T < J) & (c < L); return up, dn
@reg("Alligator de Bill Williams: las tres líneas se abren con el precio fuera")
def f(k): up, dn = alligator(k); return up & ~(np.nan_to_num(prev(up)) > 0), dn & ~(np.nan_to_num(prev(dn)) > 0)
def kijun_retro(k, s=1.0):
    h, l, c = k["h"], k["l"], k["c"]; a, b, d = int(9 * s), int(26 * s), int(52 * s); tk = (rmax(h, a) + rmin(l, a)) / 2; kj = (rmax(h, b) + rmin(l, b)) / 2
    sa = prev((tk + kj) / 2, b); sb = prev((rmax(h, d) + rmin(l, d)) / 2, b)
    return (tk > kj) & (c > np.fmax(sa, sb)) & (l <= kj) & (c > kj), (tk < kj) & (c < np.fmin(sa, sb)) & (h >= kj) & (c < kj)
@reg("Ichimoku: retroceso que toca la Kijun y cierra a favor de la tendencia")
def f(k): return kijun_retro(k)
# --- 20 dic 2026: momentum «a fuego lento» (Da, Gurun y Warachka 2014, «Frog in the Pan») ---
def fuego_lento(k, dias=28, um=0.04):
    """Rentabilidad de N días con camino continuo: muchas velas pequeñas a favor en vez de un solo salto."""
    c = k["c"]; n = max(10, int(round(dias * k["bpd"]))); r = np.sign(np.diff(c, prepend=c[0])); neto = sma(r, n); mom = c / prev(c, n) - 1
    up = (mom > 0) & (neto > um); dn = (mom < 0) & (neto < -um); return up & ~(np.nan_to_num(prev(up)) > 0), dn & ~(np.nan_to_num(prev(dn)) > 0)
@reg("Momentum a fuego lento 28 días (camino continuo, sin saltos)")
def f(k): return fuego_lento(k)
# --- 21 dic 2026: la mejor de las validadas por el buscador (inventar.py) que también gana en las 10 de control ---
@reg("RSI > 70 con volumen doble de la media (solo largos)")
def f(k):
    v = k["v"]; return (rsi(k["c"], 14) > 70) & (v > 2 * prev(sma(v, 50))), np.zeros(len(v), bool)
# --- 22 dic 2026: tres indicadores muy usados en TradingView y libros (Supertrend de Seban, QQE, KST de Pring) ---
def st_cambio(k, n=10, m=3.0):
    d = E.supertrend(k, n, m); p = prev(d); return (d > 0) & (p < 0), (d < 0) & (p > 0)
@reg("Supertrend (10, 3): cambia de color")
def f(k): return st_cambio(k)
def qqe(k, n=14, sf=5, q=4.236):
    """QQE: RSI suavizado con línea de seguimiento a 4,236 × la volatilidad del propio RSI (Wilder 2n−1)."""
    r = ema(rsi(k["c"], n), sf); dr = np.abs(r - prev(r)); w = 2 * n - 1; dar = ema(ema(np.nan_to_num(dr), w), w) * q
    tr = np.full(len(r), np.nan); x = 0.0
    for i in range(1, len(r)):
        if r[i] != r[i] or dar[i] != dar[i]: continue
        if x == 0.0: x = r[i]
        lo, hi = r[i] - dar[i], r[i] + dar[i]
        if r[i - 1] > x and r[i] > x: x = max(x, lo)
        elif r[i - 1] < x and r[i] < x: x = min(x, hi)
        elif r[i] > x: x = lo
        else: x = hi
        tr[i] = x
    return r, tr
@reg("QQE (14, 5, 4,236): RSI suavizado cruza su línea de seguimiento a favor del 50")
def f(k): r, t = qqe(k); return cu(r, t) & (r > 50), cd(r, t) & (r < 50)
def kst(c, s=1.0):
    g = lambda n: max(2, int(round(n * s))); roc = lambda n: np.nan_to_num(c / prev(c, g(n)) - 1)
    k_ = sma(roc(10), g(10)) + 2 * sma(roc(15), g(10)) + 3 * sma(roc(20), g(10)) + 4 * sma(roc(30), g(15)); return k_, sma(np.nan_to_num(k_), g(9))
@reg("Know Sure Thing (Pring): KST cruza su señal del lado del cero")
def f(k): a, b = kst(k["c"]); return cu(a, b) & (a > 0), cd(a, b) & (a < 0)
# --- 24 dic 2026: tres ideas que NO son seguir la tendencia (Connors/Alvarez, Crabel 1990, Dreiss) ---
def ibs_rev(k, um=0.2, n=200):
    """Internal Bar Strength: cierre cerca del mínimo de la vela (IBS < um) dentro de tendencia alcista (precio > media n) → compra; simétrico en corto."""
    h, l, c = k["h"], k["l"], k["c"]; ibs = (c - l) / np.maximum(h - l, 1e-12); m = sma(c, n)
    return (ibs < um) & (c > m), (ibs > 1 - um) & (c < m)
@reg("IBS: cierre en el 20 % bajo de la vela a favor de la media de 200 (reversión corta)")
def f(k): return ibs_rev(k)
def nr7(k, n=7):
    """Crabel: la vela anterior es la de rango más estrecho de las últimas n; entra al cerrar fuera de su máximo/mínimo."""
    h, l, c = k["h"], k["l"], k["c"]; r = h - l; es = r <= rmin(r, n) + 1e-12; pe = prev(es.astype(float)) > 0
    return pe & (c > prev(h)), pe & (c < prev(l))
@reg("NR7 de Crabel: ruptura de la vela más estrecha de 7")
def f(k): return nr7(k)
def chop_sale(k, n=14, um=38.2):
    """Choppiness Index (Dreiss): pasa de mercado lateral a tendencia (cruza por debajo de 38,2); dirección = signo del cambio de n velas."""
    h, l, c = k["h"], k["l"], k["c"]; tr = np.maximum(h - l, np.maximum(np.abs(h - prev(c)), np.abs(l - prev(c))))
    ch = 100 * np.log10(np.maximum(sma(np.nan_to_num(tr), n) * n, 1e-12) / np.maximum(rmax(h, n) - rmin(l, n), 1e-12)) / np.log10(n)
    x = cd(ch, lvl(ch, um)); mo = c - prev(c, n); return x & (mo > 0), x & (mo < 0)
@reg("Choppiness Index (Dreiss): sale de la zona lateral (<38,2) a favor del movimiento de 14 velas")
def f(k): return chop_sale(k)
# --- 26 dic 2026: falsas rupturas y pánico (Raschke y Connors 1995; Larry Williams; ChrisMoody/TradingView) ---
def turtle_soup(k, n=20, sep=4):
    """Turtle Soup (Street Smarts): la vela hace mínimo nuevo de n velas, el mínimo anterior de n velas tiene al menos sep velas,
    y la vela CIERRA de nuevo por encima de ese mínimo anterior (ruptura falsa) → largo; simétrico en corto."""
    h, l, c = k["h"], k["l"], k["c"]; lo = prev(rmin(l, n)); hi = prev(rmax(h, n))
    # el mínimo de n velas fue marcado hace >= sep velas: el mínimo de las sep velas previas está por encima del mínimo de n
    lo_sep_ok = prev(rmin(l, sep)) > lo + 1e-12; hi_sep_ok = prev(rmax(h, sep)) < hi - 1e-12
    return (l < lo) & (c > lo) & lo_sep_ok, (h > hi) & (c < hi) & hi_sep_ok
@reg("Turtle Soup (Raschke y Connors): mínimo nuevo de 20 que cierra otra vez dentro (ruptura falsa)")
def f(k): return turtle_soup(k)
def williams_vb(k, kk=0.5):
    """Ruptura de volatilidad de Larry Williams: la vela sube desde su apertura más de kk × el rango de la vela anterior."""
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]; r = prev(h - l); return c > o + kk * r, c < o - kk * r
@reg("Ruptura de volatilidad de Larry Williams (cierre > apertura + 0,5 × rango anterior)")
def f(k): return williams_vb(k)
def vix_fix(k, n=22, bb=20, m=2.0):
    """Williams Vix Fix (VIX sintético): (máx. de cierres de n − mínimo)/máx. Pánico = WVF sobre su banda de Bollinger superior.
    Largo cuando el pánico TERMINA (la vela anterior estaba en pánico y esta no). Corto: lo mismo con la euforia (inverso)."""
    h, l, c = k["h"], k["l"], k["c"]; w = np.nan_to_num((rmax(c, n) - l) / np.maximum(rmax(c, n), 1e-12) * 100)
    ub = sma(w, bb) + m * std(w, bb); pan = np.nan_to_num(w - ub) > 0
    wi = np.nan_to_num((h - rmin(c, n)) / np.maximum(rmin(c, n), 1e-12) * 100); ubi = sma(wi, bb) + m * std(wi, bb); eu = np.nan_to_num(wi - ubi) > 0
    return (prev(pan.astype(float)) > 0) & ~pan, (prev(eu.astype(float)) > 0) & ~eu
@reg("Williams Vix Fix: termina el pánico (largo) / la euforia (corto)")
def f(k): return vix_fix(k)
def mass_index(k, n=25, e=9, alto=27.0, bajo=26.5, mira=20, tend=9):
    """Mass Index de Donald Dorsey (1992): suma de n velas de EMA(rango)/EMA(EMA(rango)). «Joroba de giro»: el índice pasa de
    alto (27) y luego baja de bajo (26,5) en menos de mira velas. Dirección: contra la EMA de tend velas (giro): si bajaba → largo."""
    r = k["h"] - k["l"]; e1 = ema(r, e); ratio = e1 / np.maximum(ema(e1, e), 1e-12)
    mi = sma(ratio, n) * n; joroba = rmax(np.nan_to_num(mi), mira) > alto; giro = cd(mi, lvl(mi, bajo)) & joroba
    m = ema(k["c"], tend); baja = m < prev(m); return giro & baja, giro & ~baja & (m > prev(m))
@reg("Mass Index de Dorsey: joroba de giro (sube de 27 y baja de 26,5) contra la EMA 9")
def f(k): return mass_index(k)
def coppock(k, a=14, b=11, w=10):
    """Curva de Coppock (Barron's, 1962): WMA de w de (ROC a + ROC b). Largo al cruzar el cero hacia arriba; corto al revés."""
    c = k["c"]; roc = lambda n: np.nan_to_num(100 * (c / prev(c, n) - 1)); cc = wma(roc(a) + roc(b), w); cc[:max(a, b) + w] = np.nan
    return cu(cc, lvl(cc, 0)), cd(cc, lvl(cc, 0))
@reg("Curva de Coppock (14, 11, 10) cruza el cero")
def f(k): return coppock(k)
def rvi(k, n=10, zona=0.0):
    """Relative Vigor Index (John Ehlers): media de n de (cierre−apertura) suavizado 1-2-2-1 entre (máx−mín) suavizado;
    señal = 1-2-2-1 del RVI. Largo cuando cruza su señal hacia arriba estando por debajo de −zona (vuelta desde abajo)."""
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]
    sw = lambda x: (x + 2 * prev(x) + 2 * prev(x, 2) + prev(x, 3)) / 6
    num = sma(np.nan_to_num(sw(c - o)), n); den = sma(np.nan_to_num(sw(h - l)), n); v = num / np.maximum(den, 1e-12); v[:n + 3] = np.nan
    s = sw(v); return cu(v, s) & (v < -zona), cd(v, s) & (v > zona)
@reg("Relative Vigor Index (Ehlers) cruza su señal desde el lado contrario (vuelta)")
def f(k): return rvi(k, 10, 0.1)
def mama_fama(k, fl=0.5, sl=0.05):
    """MESA Adaptive Moving Average de John Ehlers (Rocket Science for Traders, 2001): media que se adapta a la fase del ciclo
    (transformada de Hilbert). Largo cuando MAMA cruza por encima de FAMA (su versión lenta); corto al revés."""
    p = (k["h"] + k["l"]) / 2; n = len(p); z = lambda: np.zeros(n)
    sm, de, I1, Q1, I2, Q2, Re, Im, per, ph, ma, fa = (z() for _ in range(12))
    ma[:] = p; fa[:] = p
    for i in range(6, n):
        sm[i] = (4 * p[i] + 3 * p[i - 1] + 2 * p[i - 2] + p[i - 3]) / 10; a = 0.075 * per[i - 1] + 0.54
        h = lambda x: (0.0962 * x[i] + 0.5769 * x[i - 2] - 0.5769 * x[i - 4] - 0.0962 * x[i - 6]) * a
        de[i] = h(sm); Q1[i] = h(de); I1[i] = de[i - 3]; jI = h(I1); jQ = h(Q1)
        I2[i] = 0.2 * (I1[i] - jQ) + 0.8 * I2[i - 1]; Q2[i] = 0.2 * (Q1[i] + jI) + 0.8 * Q2[i - 1]
        Re[i] = 0.2 * (I2[i] * I2[i - 1] + Q2[i] * Q2[i - 1]) + 0.8 * Re[i - 1]; Im[i] = 0.2 * (I2[i] * Q2[i - 1] - Q2[i] * I2[i - 1]) + 0.8 * Im[i - 1]
        pr = 360 / np.degrees(np.arctan(Im[i] / Re[i])) if Im[i] != 0 and Re[i] != 0 else per[i - 1]
        if per[i - 1] > 0: pr = min(max(pr, 0.67 * per[i - 1]), 1.5 * per[i - 1])
        pr = min(max(pr, 6), 50); per[i] = 0.2 * pr + 0.8 * per[i - 1]
        ph[i] = np.degrees(np.arctan(Q1[i] / I1[i])) if I1[i] != 0 else ph[i - 1]
        dp = max(ph[i - 1] - ph[i], 1); al = min(max(fl / dp, sl), fl)
        ma[i] = al * p[i] + (1 - al) * ma[i - 1]; fa[i] = 0.5 * al * ma[i] + (1 - 0.5 * al) * fa[i - 1]
    ma[:60] = np.nan; fa[:60] = np.nan; return cu(ma, fa), cd(ma, fa)
@reg("MAMA/FAMA de Ehlers (0,5/0,05): la media adaptativa cruza su versión lenta")
def f(k): return mama_fama(k)
def klinger(k, f=34, s=55, g=13, tend=100):
    """Oscilador de volumen de Stephen Klinger (1997): fuerza del volumen según la dirección del precio típico, EMA 34 − EMA 55,
    señal EMA 13. Klinger lo usa a favor de la tendencia: largo si KVO cruza su señal hacia arriba con el precio sobre su EMA 100."""
    h, l, c, v = k["h"], k["l"], k["c"], k["v"]; hlc = h + l + c; tr = np.where(hlc > prev(hlc), 1.0, -1.0); dm = h - l; n = len(c); cm = np.copy(dm)
    for i in range(1, n): cm[i] = (cm[i - 1] if tr[i] == tr[i - 1] else dm[i - 1]) + dm[i]
    vf = v * np.abs(2 * (dm / np.maximum(cm, 1e-12) - 1)) * tr * 100; vf[0] = 0
    kv = ema(vf, f) - ema(vf, s); sg = ema(kv, g); m = ema(c, tend); kv[:s + g] = np.nan
    return cu(kv, sg) & (c > m), cd(kv, sg) & (c < m)
@reg("Oscilador de volumen de Klinger (34, 55, 13) cruza su señal a favor de la EMA 100")
def f(k): return klinger(k)
def cerca_maximo(k, dias=365, um=0.95):
    """Cercanía al máximo de 1 año (George y Hwang 2004, «52-week high momentum»): largo cuando el cierre sube por encima del
    95 % del máximo de 365 días (vuelve a estar cerca del máximo); corto cuando baja del 105 % del mínimo de 365 días."""
    c = k["c"]; n = int(dias * k["bpd"]); hi = rmax(k["h"], n); lo = rmin(k["l"], n); r1 = c / hi; r2 = c / lo
    return cu(r1, lvl(r1, um)), cd(r2, lvl(r2, 2 - um))
@reg("Cerca del máximo de 1 año (George y Hwang): cierre sube del 95 % del máximo / baja del 105 % del mínimo")
def f(k): return cerca_maximo(k)
def holy_grail(k, n_adx=14, um=30, n_ema=20):
    """«Holy Grail» de Linda Raschke (Street Smarts, 1995): con tendencia fuerte (ADX > 30 y +DI > −DI), el precio retrocede
    hasta tocar la EMA 20; se entra cuando la vela siguiente cierra por encima del máximo de la vela que tocó la media
    (simétrico en corto). Es una entrada en retroceso dentro de la tendencia."""
    h, l, c = k["h"], k["l"], k["c"]; a, p, m = E.adx(k, n_adx); e = ema(c, n_ema)
    tl = prev(((l <= e) & (a > um) & (p > m)).astype(float)) > 0; ts = prev(((h >= e) & (a > um) & (m > p)).astype(float)) > 0
    return tl & (c > prev(h)), ts & (c < prev(l))
@reg("Holy Grail de Raschke: ADX > 30, retroceso a la EMA 20 y cierre sobre el máximo de esa vela")
def f(k): return holy_grail(k)
def triple_pantalla(k, n_t=65, n_s=14, lo=30):
    """Triple pantalla de Alexander Elder (Trading for a Living, 1993): 1.ª pantalla, tendencia de la escala superior (EMA 13
    de la vela ×5 ≈ EMA 65, subiendo); 2.ª, oscilador en contra (estocástico 14 < 30); 3.ª, entrada cuando el cierre supera el
    máximo de la vela anterior. Simétrico en corto (EMA bajando, estocástico > 70, cierre bajo el mínimo anterior)."""
    c = k["c"]; t = ema(c, n_t); lo_, hi_ = rmin(k["l"], n_s), rmax(k["h"], n_s)
    sk = sma(np.nan_to_num(100 * (c - lo_) / np.maximum(hi_ - lo_, 1e-12), nan=50.0), 3); up = t > prev(t); dn = t < prev(t)
    return up & (prev(sk) < lo) & (c > prev(k["h"])), dn & (prev(sk) > 100 - lo) & (c < prev(k["l"]))
@reg("Triple pantalla de Elder: EMA 65 a favor, estocástico en contra (<30) y ruptura de la vela anterior")
def f(k): return triple_pantalla(k)
def vidya(k, n=20, m=9):
    """VIDYA de Tushar Chande (1992): media exponencial cuya velocidad es |CMO de 9| (se acelera con tendencia, se para en
    lateral). Señal: el cierre cruza la VIDYA 20."""
    c = k["c"]; d = np.diff(c, prepend=c[0]); su = sma(np.maximum(d, 0), m) * m; sd = sma(np.maximum(-d, 0), m) * m
    cmo = np.nan_to_num(np.abs(su - sd) / np.maximum(su + sd, 1e-12)); al = 2 / (n + 1) * cmo; v = np.copy(c).astype(float)
    for i in range(1, len(c)): v[i] = al[i] * c[i] + (1 - al[i]) * v[i - 1]
    v[:n * 3] = np.nan; return cu(c, v), cd(c, v)
@reg("VIDYA de Chande (20, CMO 9): el cierre cruza la media dinámica")
def f(k): return vidya(k)
def elder_ray(k, n=13):
    """Elder-ray de Alexander Elder (1989; Trading for a Living): Bull Power = máximo − EMA 13, Bear Power = mínimo − EMA 13.
    Largo cuando la EMA 13 sube y Bear Power es negativo pero sube (el retroceso pierde fuerza); corto al revés
    (EMA baja, Bull Power positivo y bajando). Solo la primera vela en que se cumple."""
    c = k["c"]; e = ema(c, n); bull = k["h"] - e; bear = k["l"] - e
    up = (e > prev(e)) & (bear < 0) & (bear > prev(bear)); dn = (e < prev(e)) & (bull > 0) & (bull < prev(bull))
    return up & ~(np.nan_to_num(prev(up.astype(float))) > 0), dn & ~(np.nan_to_num(prev(dn.astype(float))) > 0)
@reg("Elder-ray (EMA 13): Bear Power negativo que sube con la EMA subiendo (retroceso que se agota)")
def f(k): return elder_ray(k)
def ease_mov(k, n=14):
    """Ease of Movement de Richard Arms (1996): (cambio del punto medio) × (máx − mín) / volumen, media de 14.
    El precio se mueve «con facilidad» (poco volumen para mucho recorrido). Largo al cruzar el cero hacia arriba."""
    m = (k["h"] + k["l"]) / 2; em = (m - prev(m)) * (k["h"] - k["l"]) / np.maximum(k["v"], 1e-9)
    em = np.nan_to_num(em); em = em / np.maximum(np.nan_to_num(sma(np.abs(em), 200)), 1e-12)
    x = sma(np.nan_to_num(em), n); x[:200 + n] = np.nan; return cu(x, lvl(x, 0)), cd(x, lvl(x, 0))
@reg("Ease of Movement de Arms (14) cruza el cero")
def f(k): return ease_mov(k)
def dorsey_rvi(k, n=10, s=14, um=60):
    """Relative Volatility Index de Donald Dorsey (1993): como el RSI pero con la desviación típica de 10 velas en vez del
    cambio del precio (volatilidad de subida frente a la de bajada), suavizado de Wilder 14. Largo al cruzar 60 hacia arriba,
    corto al cruzar 40 hacia abajo (uso de TradingView)."""
    c = k["c"]; sd = np.nan_to_num(std(c, n)); d = c - prev(c); u = np.where(d > 0, sd, 0.0); w = np.where(d < 0, sd, 0.0)
    a = 1.0 / s; U = np.zeros(len(c)); W = np.zeros(len(c))
    for i in range(1, len(c)): U[i] = a * u[i] + (1 - a) * U[i - 1]; W[i] = a * w[i] + (1 - a) * W[i - 1]
    r = 100 * U / np.maximum(U + W, 1e-12); r[:n + 3 * s] = np.nan; return cu(r, lvl(r, um)), cd(r, lvl(r, 100 - um))
@reg("Relative Volatility Index de Dorsey (10, 14) cruza 60 / 40")
def f(k): return dorsey_rvi(k)
