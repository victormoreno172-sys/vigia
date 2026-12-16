"""Descarga historia diaria larga de mercados no cripto para el laboratorio (Stooq y, si falla, Yahoo Finance).
Se ejecuta en GitHub Actions (workflow «Datos de mercados»). Uso: python3 mercados.py carpeta"""
import csv, io, json, os, sys, time, urllib.request, urllib.parse
OUT = sys.argv[1] if len(sys.argv) > 1 else "mercados"; os.makedirs(OUT, exist_ok=True)
# nombre: (Stooq, Yahoo)
SYM = {"ORO": ("xauusd", "GC=F"), "PLATA": ("xagusd", "SI=F"), "SP500": ("^spx", "^GSPC"), "NASDAQ": ("^ndx", "^NDX"), "DOW": ("^dji", "^DJI"),
       "DAX": ("^dax", "^GDAXI"), "IBEX": ("^ibex", "^IBEX"), "EURUSD": ("eurusd", "EURUSD=X"), "GBPUSD": ("gbpusd", "GBPUSD=X"),
       "USDJPY": ("usdjpy", "JPY=X"), "PETROLEO": ("cl.f", "CL=F"), "GAS": ("ng.f", "NG=F"), "COBRE": ("hg.f", "HG=F"), "BTC": ("btcusd", "BTC-USD")}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
def get(url, t=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read().decode()
def stooq(s):
    txt = get(f"https://stooq.com/q/d/l/?s={urllib.parse.quote(s)}&i=d")
    rows = list(csv.reader(io.StringIO(txt)))
    if len(rows) > 100 and rows[0][0].lower().startswith("date"): return txt
    raise ValueError(txt[:60])
def yahoo(s):
    j = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d", 40))
    r = j["chart"]["result"][0]; q = r["indicators"]["quote"][0]; out = ["Date,Open,High,Low,Close,Volume"]
    for i, t in enumerate(r["timestamp"]):
        v = [q[k][i] for k in ("open", "high", "low", "close")]
        if None in v: continue
        out.append(time.strftime("%Y-%m-%d", time.gmtime(t)) + "," + ",".join(f"{x:.6g}" for x in v) + f",{q['volume'][i] or 0}")
    if len(out) < 1500: raise ValueError("pocas filas")
    return "\n".join(out) + "\n"
ok = 0
for name, (s1, s2) in SYM.items():
    txt = None
    for fuente, fn, s in (("stooq", stooq, s1), ("yahoo", yahoo, s2), ("yahoo", yahoo, s2)):
        try: txt = fn(s); break
        except Exception as e: print(name, fuente, "falla:", str(e)[:80], flush=True); time.sleep(3)
    if txt:
        open(f"{OUT}/{name}.csv", "w").write(txt); n = txt.count("\n") - 1; print(name, fuente, n, "días desde", txt.split("\n")[1][:10], flush=True); ok += 1
print(ok, "de", len(SYM), "descargados", flush=True)
if ok == 0: sys.exit(1)
