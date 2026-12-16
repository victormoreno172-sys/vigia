"""Revisión diaria de la cartera de Vigía con datos frescos de Kraken (velas de 1 h desde dic 2022).
Mismas reglas que la app: entrada con orden límite al cierre de la vela, stop/objetivo en ATR, cierre por tiempo, comisiones de Kraken.
Uso: python3 revision.py carpeta_datos_largo salida.json"""
import json, sys, time, numpy as np
import estrategias as E
from examen import agg
D, OUT = sys.argv[1], sys.argv[2]
COINS = ["BTC", "ETH", "SOL"]

def rollq(x, n, q):
    o = np.full(len(x), np.nan); xx = np.nan_to_num(x, nan=np.nanmedian(x))
    for i in range(n, len(x)): o[i] = np.quantile(xx[i - n:i], q)
    return o
def calm(c):
    e20 = E.ema(c, 20); sd = E.std(c, 20); bw = 4 * sd / e20; return bw < E.rmin(bw, 120) * 1.1
def sG(k, b):
    c = k["c"]; ap = E.atr(k) / c; return None, (ap < rollq(ap, 700, 0.2)) & calm(c)
def sH(k, b):
    c = k["c"]; e50 = E.ema(c, 50); return None, ((e50 - E.prev(e50, 10)) > 0) & ((c - E.ema(c, 20)) / E.atr(k) < -2)
def sI(k, b):
    c, h, l = k["c"], k["h"], k["l"]; return (c > E.prev(E.rmax(h, 100))) & ((h - l) > 2 * E.prev(E.atr(k))), None
def sJ(k, b):
    return calm(k["c"]) & ((b / E.prev(b, 24) - 1) > 0.02), None
def sC(k, b):
    c = k["c"]; e = E.ema(c, 20); sd = E.std(c, 20); bw = 4 * sd / e; sq = E.prev(bw) < E.prev(E.rmin(bw, 121)) * 1.1
    return sq & (c > e + 2 * sd), sq & (c < e - 2 * sd)
def sD(k, b):
    c = k["c"]; e = E.ema(c, 200); r = E.rsi(c, 14); return (c > e) & (r < 40) & (E.prev(r) >= 40), (c < e) & (r > 60) & (E.prev(r) <= 60)
# id: (nombre, función, velas en min, stop ATR, objetivo ATR, máx. velas, estado, esperado por operación en el estudio de 4 años)
CART = {"G": ("Corto tras calma (4 h)", sG, 240, 2, 6, 30, "activa", 0.30), "H": ("Corto tras caída brusca (1 h)", sH, 60, 1.5, 3, 48, "activa", 0.32),
        "I": ("Ruptura de 100 velas con vela grande (4 h)", sI, 240, 2, 8, 30, "activa", 0.60), "J": ("Calma + Bitcoin fuerte (1 h)", sJ, 60, 1.5, 3, 48, "apagada", 0.23),
        "C": ("Ruptura tras calma (1 h)", sC, 60, 1.5, 3, 10**6, "apagada", 0.03), "D": ("Retroceso en tendencia (4 h)", sD, 240, 1.5, 3, 10**6, "apagada", 0.0)}

def trades(k, L, S, sl_m, tp_m, hold):
    h, l, c, t = k["h"], k["l"], k["c"], k["t"]; A = E.atr(k); n = len(c); out = []; free = 0
    L = np.zeros(n, bool) if L is None else np.nan_to_num(L).astype(bool); S = np.zeros(n, bool) if S is None else np.nan_to_num(S).astype(bool)
    for i in range(300, n - 1):
        d = 1 if L[i] else -1 if S[i] else 0
        if not d or i < free: continue
        e = c[i]; sl = A[i] * sl_m; tp = A[i] * tp_m; res = None; xf = 0.0005; last = min(n - 1, i + hold)
        for j in range(i + 1, last + 1):
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; xf = 0.0007; break
            if (d > 0 and h[j] >= e + tp) or (d < 0 and l[j] <= e - tp): res = tp; xf = 0.0002; break
        abierta = False
        if res is None:
            j = last; res = (c[j] - e) * d; abierta = last == n - 1 and hold >= 10**5
        out.append({"t": int(t[i]), "dir": "largo" if d > 0 else "corto", "r": float((res / e - 0.0002 - xf) / (sl / e)), "abierta": bool(abierta)}); free = j + 1
    return out

H1 = {c: np.array(json.load(open(f"{D}/{c}_1h.json"))) for c in COINS}
btc = dict(zip(H1["BTC"][:, 0], H1["BTC"][:, 4]))
now = time.time() * 1000; R = {}; cartera = []
for sid, (name, fn, tf, slm, tpm, hold, estado, esp) in CART.items():
    allt = []
    for c in COINS:
        a = H1[c] if tf == 60 else agg(H1[c], tf)
        k = {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}
        b = np.array([btc.get(x, np.nan) for x in k["t"]]); b = np.where(np.isnan(b), k["c"], b)
        L, S = fn(k, b)
        for x in trades(k, L, S, slm, tpm, hold): x["moneda"] = c; allt.append(x)
    if estado == "activa": cartera += allt
    def win(days):
        x = [t for t in allt if t["t"] >= now - days * 86400e3 and not t["abierta"]]; r = [t["r"] for t in x]
        return {"n": len(r), "media": round(float(np.mean(r)), 3) if r else None, "acierto": round(float(np.mean([v > 0 for v in r])), 3) if r else None, "total": round(float(np.sum(r)), 2)}
    R[sid] = {"nombre": name, "estado": estado, "esperado": esp, "d30": win(30), "d90": win(90), "d365": win(365), "todo": win(3000)}
# K · Ichimoku 4 h en 13 monedas (sale con la señal contraria, stop 2,5 ATR)
import os
try:
    import catalogo as CAT
    from examen_catalogo import sim_opp
    KC = ["BTC", "ETH", "SOL", "XRP", "LTC", "DOGE", "ADA", "DOT", "NEAR", "LINK", "AVAX", "BCH", "XMR"]; kt = []
    for c in KC:
        if not os.path.exists(f"{D}/{c}_1h.json"): continue
        a = agg(np.array(json.load(open(f"{D}/{c}_1h.json"))), 240)
        k = {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": 240, "bpd": 6, "coin": c}
        L, S = CAT.C["Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube"](k); sg = np.zeros(len(a), np.int64)
        sg[np.nan_to_num(L).astype(bool)] = 1; sg[np.nan_to_num(S).astype(bool)] = -1
        ti, rr = sim_opp(k["h"], k["l"], k["c"], E.atr(k), sg, 2.5)
        for i, r in zip(ti, rr): kt.append({"t": int(k["t"][i]), "r": float(r), "abierta": False, "moneda": c})
    allt = kt
    def winK(days):
        r = [t["r"] for t in allt if t["t"] >= now - days * 86400e3]
        return {"n": len(r), "media": round(float(np.mean(r)), 3) if r else None, "acierto": round(float(np.mean([v > 0 for v in r])), 3) if r else None, "total": round(float(np.sum(r)), 2)}
    R["K"] = {"nombre": "Ichimoku 4 h en %d monedas" % len(set(t["moneda"] for t in kt)), "estado": "activa", "esperado": 0.5, "d30": winK(30), "d90": winK(90), "d365": winK(365), "todo": winK(3000)}
    cartera += [t for t in kt]
except Exception as e:
    print("K no calculada:", e)
# cartera activa: riesgo 1 % por operación (aprox., sin solapes entre estrategias) → resultado y peor bache del último año
cs = sorted([t for t in cartera if t["t"] >= now - 365 * 86400e3 and not t["abierta"]], key=lambda t: t["t"]); bal = 1.0; pk = 1.0; dd = 0.0
for t in cs: bal *= 1 + 0.01 * t["r"]; pk = max(pk, bal); dd = min(dd, bal / pk - 1)
res = {"fecha": time.strftime("%Y-%m-%d"), "estrategias": R, "cartera_365": {"operaciones": len(cs), "resultado_pct": round((bal - 1) * 100, 1), "peor_bache_pct": round(dd * 100, 1)}}
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
for sid, v in R.items(): print(sid, v["estado"], "30d", v["d30"]["media"], v["d30"]["n"], "| 90d", v["d90"]["media"], v["d90"]["n"], "| 1 año", v["d365"]["media"], v["d365"]["n"], "| 4 años", v["todo"]["media"], v["todo"]["n"])
print("cartera último año:", res["cartera_365"])
