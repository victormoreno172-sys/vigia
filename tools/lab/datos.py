"""Baja de Kraken (público, sin cuenta) un año de velas de 15 min de los perpetuos y la financiación por hora.
Uso: python3 datos.py [carpeta] [días]"""
import json, os, sys, time, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else "datos"
DIAS = int(sys.argv[2]) if len(sys.argv) > 2 else 365
SYM = {"BTC": "PF_XBTUSD", "ETH": "PF_ETHUSD", "SOL": "PF_SOLUSD"}
os.makedirs(OUT, exist_ok=True)

def get(u):
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(u, timeout=30))
        except Exception:
            time.sleep(2 + 3 * k)
    raise SystemExit("Kraken no responde: " + u)

T = int(time.time())
for c, s in SYM.items():
    out, f = {}, T - DIAS * 86400
    while f < T:
        j = get(f"https://futures.kraken.com/api/charts/v1/trade/{s}/15m?from={f}&to={T}")
        cs = j.get("candles", [])
        if not cs:
            break
        for x in cs:
            out[x["time"]] = [float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]), float(x["volume"])]
        nf = cs[-1]["time"] // 1000 + 1
        if nf <= f:
            break
        f = nf
    k = sorted(out)
    json.dump([[t] + out[t] for t in k], open(f"{OUT}/{c}_15m.json", "w"))
    fr = get(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={s}").get("rates", [])
    json.dump([[int(time.mktime(time.strptime(r["timestamp"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone) * 1000, r["relativeFundingRate"]] for r in fr], open(f"{OUT}/{c}_funding.json", "w"))
    print(c, len(k), "velas de 15 min,", len(fr), "horas de financiación")
