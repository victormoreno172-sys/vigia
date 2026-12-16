"""Investigación de otros mercados con historia diaria larga (rama «datos» del repositorio, carpeta mercados/).
Tres familias clásicas, cada una con su forma de salir, en tres periodos: 2000-2009, 2010-2017, 2018-hoy.
Uso: python3 otros.py carpeta_mercados"""
import csv, sys, numpy as np
import estrategias as E
D = sys.argv[1]
ACT = {"Índices": ["SP500", "NASDAQ", "DOW", "DAX", "IBEX"], "Metales": ["ORO", "PLATA", "COBRE"], "Energía": ["PETROLEO", "GAS"], "Divisas": ["EURUSD", "GBPUSD", "USDJPY"]}
CUTS = [("2000-2009", 946684800e3, 1262304000e3), ("2010-2017", 1262304000e3, 1514764800e3), ("2018-hoy", 1514764800e3, 2e12)]
COST = 0.0015  # comisiones + horquilla, ida y vuelta (perpetuos de Kraken / CFD)
def load(n):
    r = list(csv.reader(open(f"{D}/{n}.csv")))[1:]; t = []; o = []; h = []; l = []; c = []
    import calendar, time
    for x in r:
        try: v = [float(x[1]), float(x[2]), float(x[3]), float(x[4])]
        except: continue
        if min(v) <= 0: continue
        t.append(calendar.timegm(time.strptime(x[0], "%Y-%m-%d")) * 1000.0); o.append(v[0]); h.append(v[1]); l.append(v[2]); c.append(v[3])
    a = np.array([t, o, h, l, c]).T; a = a[a[:, 0] >= 915148800e3]  # desde 1999 (calentamiento)
    return {"t": a[:, 0], "o": a[:, 1], "h": np.maximum(a[:, 2], a[:, 4]), "l": np.minimum(a[:, 3], a[:, 4]), "c": a[:, 4], "v": np.ones(len(a)), "tf": 1440, "bpd": 1, "coin": n}

def tortugas(k, nin=55, nout=20, stop=2.0, solo_largo=False):
    """Seguimiento de tendencia clásico: entra al romper el máximo/mínimo de nin días, sale al romper el contrario de nout días o en el stop de 2 ATR."""
    c, h, l, t = k["c"], k["h"], k["l"], k["t"]; A = E.atr(k, 20); hi = E.prev(E.rmax(h, nin)); lo = E.prev(E.rmin(l, nin))
    xo_l = E.prev(E.rmin(l, nout)); xo_s = E.prev(E.rmax(h, nout)); out = []; i = 250; n = len(c)
    while i < n - 1:
        d = 1 if c[i] > hi[i] else (-1 if c[i] < lo[i] and not solo_largo else 0)
        if not d: i += 1; continue
        e = c[i]; R = A[i] * stop; sl = e - d * R; j = i + 1
        while j < n:
            if (d > 0 and l[j] <= sl) or (d < 0 and h[j] >= sl): x = sl; break
            if (d > 0 and c[j] < xo_l[j]) or (d < 0 and c[j] > xo_s[j]): x = c[j]; break
            j += 1
        else: x = c[-1]; j = n - 1
        out.append((t[i], ((x - e) * d / e - COST) / (R / e))); i = j + 1
    return out
def media200(k):
    """Siempre a favor de la media de 200 días: largo por encima, corto por debajo (sale al cruzar)."""
    c, t = k["c"], k["t"]; m = E.sma(c, 200); A = E.atr(k, 20); out = []; i = 250; n = len(c)
    while i < n - 1:
        d = 1 if c[i] > m[i] else -1; e = c[i]; R = A[i] * 2; j = i + 1
        while j < n and (c[j] > m[j]) == (d > 0): j += 1
        j = min(j, n - 1); out.append((t[i], ((c[j] - e) * d / e - COST) / (R / e))); i = j
    return out
def connors(k):
    """RSI-2 de Larry Connors: compra si RSI(2) < 10 estando sobre la media de 200; vende al cerrar por encima de la media de 5. (Solo largos.)"""
    c, t = k["c"], k["t"]; r = E.rsi(c, 2); m200 = E.sma(c, 200); m5 = E.sma(c, 5); A = E.atr(k, 20); out = []; i = 250; n = len(c)
    while i < n - 1:
        if not (c[i] > m200[i] and r[i] < 10): i += 1; continue
        e = c[i]; R = A[i] * 2; j = i + 1
        while j < n and c[j] <= m5[j] and j - i < 10: j += 1
        j = min(j, n - 1); out.append((t[i], ((c[j] - e) / e - COST) / (R / e))); i = j + 1
    return out
FAM = {"Tortugas 55/20 (largos y cortos)": tortugas, "Tortugas 55/20 solo largos": lambda k: tortugas(k, solo_largo=True),
       "Tortugas rápidas 20/10": lambda k: tortugas(k, 20, 10), "Media de 200 días": media200, "RSI-2 de Connors (solo largos)": connors}
for fam, fn in FAM.items():
    print("\n==", fam)
    for grp, names in ACT.items():
        for nm in names:
            k = load(nm); tr = fn(k); s = f"  {grp:<8} {nm:<9}"
            for lab, a, b in CUTS:
                r = [x for t, x in tr if a <= t < b]; s += f" | {lab} {np.mean(r) if r else 0:+.2f} ({len(r)})"
            print(s)
