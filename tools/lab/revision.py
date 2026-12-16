"""Revisión diaria de las estrategias de Vigía con datos frescos de Kraken.
Calcula, con las MISMAS reglas que la app (velas cerradas, stop 1,5 ATR, objetivo 3 ATR, una operación a la vez por moneda),
cómo han ido en los últimos 30, 90 y 365 días, y deja los números en un JSON para que el analista escriba su nota.
Uso: python3 revision.py carpeta_datos salida.json"""
import json, sys, time, numpy as np
import estrategias as E
from examen import agg, COST, COINS  # noqa
D, OUT = sys.argv[1], sys.argv[2]
ACTIVAS = {"C": ("Compresión de Bollinger y ruptura (estrategia C de Vigía)", 60, "activa"),
           "D": ("Retroceso en tendencia RSI 40/60 (estrategia D de Vigía)", 240, "activa"),
           "E": ("IBS: cierra en el 15 % bajo de la vela, con tendencia", 240, "observación")}
ESPERADO = {"C": 0.27, "D": 0.32, "E": 0.10}

def trades(k, L, S, hold=10**6):
    o, h, l, c, t = k["o"], k["h"], k["l"], k["c"], k["t"]; A = E.atr(k); n = len(c); out = []; free = 0
    for i in range(220, n - 1):
        d = 1 if L[i] else -1 if S[i] else 0
        if not d or i < free: continue
        e = o[i + 1]; sl = A[i] * 1.5; tp = A[i] * 3; res = None
        for j in range(i + 1, min(n, i + 1 + hold)):
            if (d > 0 and l[j] <= e - sl) or (d < 0 and h[j] >= e + sl): res = -sl; break
            if (d > 0 and h[j] >= e + tp) or (d < 0 and l[j] <= e - tp): res = tp; break
        if res is None: j = n - 1; res = (c[j] - e) * d
        out.append({"t": int(t[i]), "dir": "largo" if d > 0 else "corto", "r": float((res / e - COST) / (sl / e)), "abierta": res is None}); free = j + 1
    return out

now = time.time() * 1000; R = {}
for sid, (name, tf, estado) in ACTIVAS.items():
    fn = E.E[name][0]; allt = []
    for c in COINS:
        a = agg(np.array(json.load(open(f"{D}/{c}_15m.json"))), tf)
        k = {"t": a[:, 0], "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "tf": tf, "bpd": 1440 // tf, "coin": c}
        L, S = fn(k, 1.0)
        for x in trades(k, np.nan_to_num(L).astype(bool), np.nan_to_num(S).astype(bool)): x["moneda"] = c; allt.append(x)
    def win(days):
        x = [t for t in allt if t["t"] >= now - days * 86400e3 and not t["abierta"]]; r = [t["r"] for t in x]
        return {"n": len(r), "media": round(float(np.mean(r)), 3) if r else None, "acierto": round(float(np.mean([v > 0 for v in r])), 3) if r else None, "total": round(float(np.sum(r)), 2)}
    R[sid] = {"nombre": name, "estado": estado, "esperado": ESPERADO[sid], "d30": win(30), "d90": win(90), "d365": win(365),
              "ultimas": sorted(allt, key=lambda t: -t["t"])[:5]}
json.dump({"fecha": time.strftime("%Y-%m-%d"), "estrategias": R}, open(OUT, "w"), ensure_ascii=False, indent=1)
for sid, v in R.items(): print(sid, v["estado"], "30d", v["d30"], "90d", v["d90"], "365d", v["d365"])
