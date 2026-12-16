"""Baja de Kraken (público) todas las velas de 1 h disponibles de los perpetuos (desde dic 2022).
Uso: python3 datos_largo.py carpeta [XRP,LTC,...] [1h|15m|5m]"""
import json, os, sys, time, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else "datos_largo"; os.makedirs(OUT, exist_ok=True)
SYM = {"BTC": "PF_XBTUSD", "ETH": "PF_ETHUSD", "SOL": "PF_SOLUSD"}
if len(sys.argv) > 2 and sys.argv[2]: SYM = {c: "PF_" + ("XBT" if c == "BTC" else c) + "USD" for c in sys.argv[2].split(",")}
IV = sys.argv[3] if len(sys.argv) > 3 else "1h"  # 1h, 15m, 5m…
def get(u):
    for k in range(5):
        try: return json.load(urllib.request.urlopen(u, timeout=30))
        except Exception: time.sleep(2 + 3 * k)
    raise SystemExit("Kraken no responde")
T = int(time.time())
for c, s in SYM.items():
    out, f = {}, T - 1500 * 86400
    while f < T:
        cs = get(f"https://futures.kraken.com/api/charts/v1/trade/{s}/{IV}?from={f}&to={T}").get("candles", [])
        if not cs: f += 60 * 86400; continue
        for x in cs: out[x["time"]] = [float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]), float(x["volume"])]
        nf = cs[-1]["time"] // 1000 + 1
        if nf <= f: break
        f = nf
    if not out: print(c, "sin datos"); continue
    k = sorted(out); json.dump([[t] + out[t] for t in k], open(f"{OUT}/{c}_{IV}.json", "w"))
    print(c, len(k), time.strftime("%d/%m/%Y", time.gmtime(k[0] / 1000)), "→", time.strftime("%d/%m/%Y", time.gmtime(k[-1] / 1000)))
