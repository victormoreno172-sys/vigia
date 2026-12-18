"""Viernes 18 dic 2026. Ejecución REAL de K (Ichimoku 4 h, 13 monedas) simulada con velas de 1 h:
 1) ¿qué pasa si Bictor tarda en poner la orden y la app la caduca (2 h o precio a más de 0,5 %)? ¿Las perdidas son buenas o malas?
 2) ¿compensa entrar tarde a mercado en vez de perder la operación?
 3) financiación verdadera hora a hora (último año, lo que da Kraken) y el filtro de financiación de la app.
 4) Canal de Keltner junto a K: ¿suma o repite? (correlación diaria a precio de mercado)
Uso: python3 ejecucion.py carpeta_datos_largo"""
import sys, json, time, urllib.request, numpy as np
import examen_catalogo as X, catalogo as CAT, estrategias as E
D = X.D = sys.argv[1]; ALL = X.MAJ + X.CTRL; Y = X.Y; HR = 3600e3
ICH = "Ichimoku: cruce Tenkan/Kijun por encima/debajo de la nube"; KEL = "Canal de Keltner (EMA 20 ± 2 ATR): cierre fuera del canal"
H1 = {c: X.load(c, 60) for c in ALL}; H4 = {c: X.load(c, 240) for c in ALL}
def sig(k, name):
    L, S = CAT.C[name](k); s = np.zeros(len(k["c"]), int); s[np.nan_to_num(L).astype(bool)] = 1; s[np.nan_to_num(S).astype(bool)] = -1; return s
SG = {(c, n): sig(H4[c], n) for c in ALL for n in (ICH, KEL)}; AT = {c: E.atr(H4[c]) for c in ALL}

def run(c, name=ICH, delay=0, modo="app", lim=0.005, valid=2, slip=0.0005, rates=None, filtro=None):
    """Devuelve (operaciones, perdidas). modo: 'ideal' entra siempre al cierre; 'app' orden límite con retraso y caducidad;
    'mercado' entra a mercado tras el retraso sea cual sea el precio. Nunca se usa nada posterior al momento de decidir."""
    k4, k1 = H4[c], H1[c]; s = SG[(c, name)]; A = AT[c]; n1 = len(k1["c"]); t1 = k1["t"]; out = []; miss = []; free = 0
    for i in np.nonzero(s)[0]:
        if i < 300 or i >= len(s) - 1 or i < free: continue
        d = s[i]; e = k4["c"][i]; st = e - d * 2.5 * A[i]; t0 = k4["t"][i] + 4 * HR; j0 = np.searchsorted(t1, t0)
        if j0 + delay >= n1: continue
        why = None; p = e; fee = 0.0002; jin = j0
        if filtro and rates is not None:
            f = rates[c].get(t0 - HR, 0.0)
            if d * f > filtro: why = "financiación"
        if modo != "ideal" and why is None:
            jd = j0 + delay; pre = range(j0, jd)
            if any((k1["l"][j] <= st) if d > 0 else (k1["h"][j] >= st) for j in pre): why = "stop antes"
            elif modo == "mercado": p = k1["o"][jd] * (1 + d * slip); fee = 0.0005; jin = jd
            else:
                px = [k1["c"][j] for j in pre] + [k1["o"][jd]]
                if any(abs(x / e - 1) > lim for x in px): why = "precio lejos"
                else:
                    why = "no tocó"
                    for j in range(jd, min(n1, j0 + valid)):
                        if (k1["l"][j] <= e) if d > 0 else (k1["h"][j] >= e): why = None; jin = j; break
        # salida (idéntica siempre): stop o cruce contrario al cierre de 4 h
        opp = next((m for m in range(i + 1, len(s)) if s[m] == -d), None)
        jx = n1 - 1 if opp is None else min(n1 - 1, np.searchsorted(t1, k4["t"][opp] + 4 * HR) - 1)
        if jx < jin: continue  # la señal contraria llegó antes de entrar: no hay operación
        hit = np.nonzero((k1["l"][jin:jx + 1] <= st) if d > 0 else (k1["h"][jin:jx + 1] >= st))[0]
        if len(hit): jx = jin + hit[0]; xp = st; xf = 0.0007
        else: xp = k1["c"][jx]; xf = 0.0005
        risk = abs(p - st) / p; r = ((xp - p) * d / p - fee - xf) / risk; fr = 0.0
        if rates is not None: fr = d * sum(rates[c].get(t, 0.0) for t in t1[jin:jx + 1]) / risk
        rec = dict(c=c, t=float(t0), jin=jin, jx=int(jx), d=int(d), p=p, risk=risk, r=r, rf=r - fr, why=why)
        if why: miss.append(rec); continue
        out.append(rec); free = np.searchsorted(k4["t"], t1[jx], side="right") 
    return out, miss
def res(lab, O, M=()):
    g = [x for x in O if x["c"] in X.MAJ]; q = [x for x in O if x["c"] in X.CTRL]
    f = lambda L: " ".join("%+.2f" % np.mean([x["r"] for x in L if Y[i] <= x["t"] < Y[i + 1]] or [np.nan]) for i in range(4))
    pos = sum(np.mean([x["r"] for x in q if x["c"] == c] or [0]) > 0 for c in X.CTRL)
    m = f" | perdidas {len(M)} ({100*len(M)/max(1,len(M)+len(O)):.0f} %) que habrían dado {np.mean([x['r'] for x in M]):+.2f}" if len(M) else ""
    print(f"  {lab:<34} {len(O):4d} ops media {np.mean([x['r'] for x in O]):+.2f} suma {sum(x['r'] for x in O):+6.0f} R | grandes {f(g)} | control {f(q)} ({pos}/10){m}", flush=True)
def todo(**kw):
    O, M = [], []
    for c in ALL: o, m = run(c, **kw); O += o; M += m
    return O, M
if __name__ == "__main__":
    print("1) Orden límite de la app según lo que tarde Bictor (caduca a las 2 h o si el precio se va más de un 0,5 %)")
    res("Ideal (siempre al cierre)", *todo(modo="ideal"))
    for dl in (0, 1): res(f"App, tarda {dl} h", *todo(delay=dl))
    print("   Con más margen de precio/tiempo, siempre límite al precio de la señal:")
    for lim, v in ((0.01, 2), (0.02, 4), (0.03, 8), (0.05, 24)): 
        for dl in (0, 1): res(f"lejos {lim*100:.0f} %, {v} h, tarda {dl} h", *todo(delay=dl, lim=lim, valid=v))
    print("2) Entrar a mercado tras el retraso (comisión 0,05 % + 0,05 % de deslizamiento), mismo stop")
    for dl in (0, 1, 2, 4, 8, 12, 24): res(f"Mercado, tarda {dl} h", *todo(modo="mercado", delay=dl))
    for sl in (0.001, 0.002, 0.004): res(f"Mercado 1 h, desliz. {sl*100:.1f} %", *todo(modo="mercado", delay=1, slip=sl))
    print("3) Financiación real, último año")
    R = {}
    for c in ALL:
        s = "PF_XBTUSD" if c == "BTC" else f"PF_{c}USD"
        r = json.load(urllib.request.urlopen(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={s}", timeout=60))["rates"]
        R[c] = {float(np.datetime64(x["timestamp"][:-1], "ms").astype(np.int64)): x["relativeFundingRate"] for x in r}
    Y0 = max(min(v) for v in R.values())
    for lab, fl in (("sin filtro", None), ("filtro de la app (0,005 %/h)", 5e-5), ("filtro más duro (0,002 %/h)", 2e-5)):
        O, M = todo(modo="ideal", rates=R, filtro=fl); O = [x for x in O if x["t"] >= Y0]; M = [x for x in M if x["t"] >= Y0]
        for dd, nm in ((0, "todas"), (1, "largos"), (-1, "cortos")):
            q = [x for x in O if dd in (0, x["d"])]
            print(f"  {lab:<30} {nm:<7} {len(q):4d} ops sin financiación {np.mean([x['r'] for x in q]):+.3f} → con ella {np.mean([x['rf'] for x in q]):+.3f}" + (f" | filtradas {len(M)}: {np.mean([x['rf'] for x in M]):+.2f}" if M and dd == 0 else ""))
    print("4) Keltner 4 h (sale con la contraria) frente a K")
    O, _ = todo(modo="ideal"); Q, _ = todo(modo="ideal", name=KEL); res("K", O); res("Keltner", Q)
    d0 = int(min(H1[c]["t"][0] for c in ALL) // 86400e3); nd = int(max(H1[c]["t"][-1] for c in ALL) // 86400e3) - d0 + 1
    def diaria(T):
        v = np.zeros(nd)
        for x in T:
            k = H1[x["c"]]; px = k["c"][x["jin"]:x["jx"] + 1] * 1.0; eq = (px - x["p"]) * x["d"] / x["p"] / x["risk"]; eq[-1] = x["r"]
            np.add.at(v, (k["t"][x["jin"]:x["jx"] + 1] // 86400e3).astype(int) - d0, np.diff(np.r_[0, eq]))
        return v
    a, b = diaria(O), diaria(Q); i0 = int(X.Y[0] // 86400e3) - d0
    a, b = a[60:], b[60:]
    w = lambda v, n: v[:len(v) // n * n].reshape(-1, n).sum(1)
    print(f"  correlación diaria {np.corrcoef(a,b)[0,1]:.2f} · semanal {np.corrcoef(w(a,7),w(b,7))[0,1]:.2f} · mensual {np.corrcoef(w(a,30),w(b,30))[0,1]:.2f}")
    def st(lab, v):
        eq = np.cumsum(v); dd = (eq - np.maximum.accumulate(eq)).min(); print(f"  {lab:<26} total {eq[-1]:+6.0f} R · peor bache {dd:6.0f} R · total/bache {eq[-1]/-dd:5.1f} · Sharpe {v.mean()/v.std()*365**.5:.2f}")
    st("K", a); st("Keltner", b); st("Mitad K + mitad Keltner", (a + b) / 2)
