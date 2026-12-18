"""Cartera REAL de la app simulada con las reglas de Bictor: riesgo por estrategia sobre el saldo del momento,
operaciones a la vez (K máx. N abiertas, una por moneda), freno al −20 % desde el máximo (medio riesgo) y parada al −35 %.
El saldo se mueve al CERRAR cada operación, así que cuenta lo que se pierde cuando varias caen juntas.
(revision.py da una cifra orientativa al 1 % sin límites; esta es la que vale para el riesgo de verdad.)
Uso: python3 cartera_real.py carpeta_datos_largo"""
import sys, json, time, numpy as np
import estrategias as E, catalogo as CAT
from examen import agg
D = sys.argv[1]
src = open("revision.py").read().split("def trades")[0].split("COINS = ")[1]
exec("COINS = " + src)   # sG, sH, sI y CART tal cual están en revision.py

def tr_fix(k, L, S, sl_m, tp_m, hold):
    h, l, c, t = k["h"], k["l"], k["c"], k["t"]; A = E.atr(k); n = len(c); out = []; free = 0
    L = np.zeros(n, bool) if L is None else np.nan_to_num(L).astype(bool); S = np.zeros(n, bool) if S is None else np.nan_to_num(S).astype(bool)
    for i in range(300, n - 1):
        d = 1 if L[i] else -1 if S[i] else 0
        if not d or i < free: continue
        e = c[i]; sl = A[i] * sl_m; tp = A[i] * tp_m; res = None; xf = 0.0005; last = min(n - 1, i + hold)
        for j in range(i + 1, last + 1):
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; xf = 0.0007; break
            if (d > 0 and h[j] >= e + tp) or (d < 0 and l[j] <= e - tp): res = tp; xf = 0.0002; break
        if res is None: j = last; res = (c[j] - e) * d
        out.append((int(t[i]), int(t[j]), float((res / e - 0.0002 - xf) / (sl / e)))); free = j + 1
    return out
def tr_opp(k, sig, slm=2.5):
    h, l, c, t = k["h"], k["l"], k["c"], k["t"]; A = E.atr(k); n = len(c); out = []; free = 0
    for i in range(300, n - 1):
        d = sig[i]
        if d == 0 or i < free: continue
        e = c[i]; sl = A[i] * slm; res = np.nan; xf = 0.0005; j = i + 1
        while j < n:
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; xf = 0.0007; break
            if sig[j] == -d: res = (c[j] - e) * d; break
            j += 1
        if np.isnan(res): j = n - 1; res = (c[j] - e) * d
        out.append((int(t[i]), int(t[j]), float((res / e - 0.0002 - xf) / (sl / e)))); free = j + 1
    return out
def K_(c, tf):
    a = np.array(json.load(open(f"{D}/{c}_1h.json"))); a = a if tf == 60 else agg(a, tf)
    return {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}
EV = []  # (entrada, salida, r, estrategia, moneda)
for sid in ("G", "H", "I"):
    name, fn, tf, slm, tpm, hold, *_ = CART[sid]
    for c in COINS:
        k = K_(c, tf); L, S = fn(k, k["c"])
        EV += [(a, b, r, sid, c) for a, b, r in tr_fix(k, L, S, slm, tpm, hold)]
for c in ["BTC", "ETH", "SOL", "XRP", "LTC", "DOGE", "ADA", "DOT", "NEAR", "LINK", "AVAX", "BCH", "XMR"]:
    k = K_(c, 240); L, S = CAT.C["Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube"](k); sg = np.zeros(len(k["c"]), np.int64)
    sg[np.nan_to_num(L).astype(bool)] = 1; sg[np.nan_to_num(S).astype(bool)] = -1
    EV += [(a, b, r, "K", c) for a, b, r in tr_opp(k, sg)]
EV.sort()

def sim(risk, maxK, desde=0, freno=True, parada=True):
    """risk: dict estrategia→riesgo. Devuelve (operaciones, resultado %, peor bache %, ¿parada?, fecha de parada)."""
    bal = pk = 1.0; dd = 0.0; abiertas = []; n = 0; parado = None
    for a, b, r, sid, c in [e for e in EV if e[0] >= desde]:
        # cerrar las que terminaron antes de esta entrada
        for x in sorted([x for x in abiertas if x[0] <= a]):
            bal += x[1] * x[2]; pk = max(pk, bal); dd = min(dd, bal / pk - 1)
            if parada and bal / pk - 1 <= -0.35 and parado is None: parado = x[0]
        abiertas = [x for x in abiertas if x[0] > a]
        if parado: break
        if sid == "K" and sum(1 for x in abiertas if x[3] == "K") >= maxK: continue
        if any(x[3] == sid and x[4] == c for x in abiertas): continue
        f = risk[sid] * (0.5 if freno and bal / pk - 1 <= -0.20 else 1)
        abiertas.append((b, bal * f, r, sid, c)); n += 1
    if not parado:
        for x in sorted(abiertas): bal += x[1] * x[2]; pk = max(pk, bal); dd = min(dd, bal / pk - 1)
    return n, (bal - 1) * 100, dd * 100, parado

now = time.time() * 1000; Y1 = now - 365 * 86400e3
CFG = [("ACTUAL: G/H/I 3 %, K 2 % sin límite", {"G": .03, "H": .03, "I": .03, "K": .02}, 99),
       ("G/H/I 2 %, K 1 % sin límite", {"G": .02, "H": .02, "I": .02, "K": .01}, 99),
       ("G/H/I 2 %, K 0,7 % sin límite", {"G": .02, "H": .02, "I": .02, "K": .007}, 99),
       ("G/H/I 2 %, K 0,5 % sin límite", {"G": .02, "H": .02, "I": .02, "K": .005}, 99),
       ("G/H/I 1,5 %, K 0,7 % sin límite", {"G": .015, "H": .015, "I": .015, "K": .007}, 99),
       ("Antes: G/H/I 3 %, K 2 % máx 5", {"G": .03, "H": .03, "I": .03, "K": .02}, 5),
       ("G/H/I 2 %, K 1,5 % máx 5", {"G": .02, "H": .02, "I": .02, "K": .015}, 5),
       ("G/H/I 2 %, K 1 % máx 5", {"G": .02, "H": .02, "I": .02, "K": .01}, 5),
       ("G/H/I 1,5 %, K 1 % máx 5", {"G": .015, "H": .015, "I": .015, "K": .01}, 5),
       ("G/H/I 3 %, K 1 % máx 3", {"G": .03, "H": .03, "I": .03, "K": .01}, 3),
       ("G/H/I 2 %, K 1 % máx 3", {"G": .02, "H": .02, "I": .02, "K": .01}, 3),
       ("Solo K 2 % máx 5", {"G": 0, "H": 0, "I": 0, "K": .02}, 5),
       ("Solo G/H/I 3 %", {"G": .03, "H": .03, "I": .03, "K": 0}, 0)]
fmt = lambda t: time.strftime("%d/%m/%Y", time.gmtime(t / 1000)) if t else "no"
res = {}
for lab, rk, mk in CFG:
    a = sim(rk, mk, Y1); b = sim(rk, mk, 0); bsp = sim(rk, mk, 0, parada=False)
    res[lab] = {"año": a, "4años": b}
    print(f"{lab:<34} último año: {a[0]:4d} ops {a[1]:+8.1f} % bache {a[2]:6.1f} % parada {fmt(a[3])} | 4 años: bache {b[2]:6.1f} % parada {fmt(b[3])} | 4 años sin parada: {bsp[1]:+10.0f} % bache {bsp[2]:6.1f} %")
# peor momento de K: cuántas K se pierden seguidas
ks = [e for e in EV if e[3] == "K"]; run = worst = 0
for e in ks:
    run = run + e[2] if e[2] < 0 else 0; worst = min(worst, run)
print("K: peor racha seguida (en R, sin límite):", round(worst, 1))

# 18 dic 2026: bache A PRECIO DE MERCADO (cuenta también lo que sube y baja en las operaciones abiertas, que es lo que se ve en Kraken), sin parada
H1c = {c: K_(c, 60) for c in {e[4] for e in EV}}; KSG = {}; DAT = {}
for c in H1c:
    k = K_(c, 240); L, S = CAT.C["Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube"](k); KSG[c] = dict(zip(k["t"], np.where(np.nan_to_num(L).astype(bool), 1, np.where(np.nan_to_num(S).astype(bool), -1, 0))))
    for tf in (60, 240): q = K_(c, tf); DAT[c, tf] = dict(zip(q["t"], zip(q["c"], E.atr(q))))
CAM = []
for a, b, r, sid, c in EV:   # camino diario en R de cada operación: ganancia latente a las 00:00 y resultado final al cerrar
    tf, slm = (240, 2.5) if sid == "K" else (CART[sid][2], CART[sid][3]); d = {"G": -1, "H": -1, "I": 1}.get(sid) or KSG[c][a]
    e, at = DAT[c, tf][a]; k = H1c[c]; t0 = a + tf * 6e4; t1 = b + tf * 6e4
    g = np.arange(int(t0 // 864e5) + 1, int(np.ceil(t1 / 864e5))); ix = np.clip(np.searchsorted(k["t"], g * 864e5) - 1, 0, len(k["c"]) - 1)
    CAM.append((t0, t1, r, sid, c, dict(zip(g.tolist(), ((k["c"][ix] - e) * d / (at * slm)).tolist()))))
def mtm(risk, maxK, desde=0, freno=True):
    ev = sorted([x for x in CAM if x[0] >= desde], key=lambda x: x[0]); bal = pk = pkc = 1.0; dd = 0.0; op = []; i = 0; cuando = None
    for day in range(int(ev[0][0] // 864e5), int(max(x[1] for x in ev) // 864e5) + 2):
        while True:
            te = ev[i][0] if i < len(ev) else 9e15; tc = min([x[0][1] for x in op], default=9e15)
            if min(te, tc) > day * 864e5: break
            if tc <= te:
                x = min(op, key=lambda x: x[0][1]); op.remove(x); bal += x[0][2] * x[1]; pkc = max(pkc, bal)
            else:
                x = ev[i]; i += 1
                if (x[3] == "K" and sum(1 for y in op if y[0][3] == "K") >= maxK) or any(y[0][3:5] == x[3:5] for y in op): continue
                op.append((x, bal * risk[x[3]] * (0.5 if freno and bal / pkc - 1 <= -0.20 else 1)))
        eq = bal + sum(x[5].get(day, 0.0) * s for x, s in op); pk = max(pk, eq)
        if eq / pk - 1 < dd: dd = eq / pk - 1; cuando = day * 864e5
    return (bal - 1) * 100, dd * 100, cuando
print("\nA precio de mercado (con lo abierto), sin parada:")
for lab, rk, mk in CFG:
    a = mtm(rk, mk, Y1); b = mtm(rk, mk)
    print(f"{lab:<34} último año: {a[0]:+7.0f} % bache {a[1]:6.1f} % ({fmt(a[2])}) | 4 años: bache {b[1]:6.1f} % ({fmt(b[2])})")
