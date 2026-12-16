"""Descarga historia diaria larga de mercados no cripto (fuente pública: Stooq) para el laboratorio.
Se ejecuta en GitHub Actions (workflow «Datos de mercados»). Uso: python3 mercados.py carpeta"""
import csv, io, os, sys, time, urllib.request, urllib.parse
OUT = sys.argv[1] if len(sys.argv) > 1 else "mercados"; os.makedirs(OUT, exist_ok=True)
SYM = {"ORO": "xauusd", "PLATA": "xagusd", "SP500": "^spx", "NASDAQ": "^ndx", "DOW": "^dji", "DAX": "^dax", "IBEX": "^ibex",
       "EURUSD": "eurusd", "GBPUSD": "gbpusd", "USDJPY": "usdjpy", "PETROLEO": "cl.f", "GAS": "ng.f", "COBRE": "hg.f", "BTC": "btcusd"}
ok = 0
for name, s in SYM.items():
    url = f"https://stooq.com/q/d/l/?s={urllib.parse.quote(s)}&i=d"
    for k in range(4):
        try:
            txt = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode()
            rows = list(csv.reader(io.StringIO(txt)))
            if len(rows) > 100 and rows[0][0].lower().startswith("date"):
                open(f"{OUT}/{name}.csv", "w").write(txt); print(name, len(rows) - 1, "días desde", rows[1][0]); ok += 1; break
            print(name, "respuesta rara:", txt[:80].replace("\n", " "))
        except Exception as e:
            print(name, "error", e)
        time.sleep(3 + 5 * k)
    time.sleep(2)
print(ok, "de", len(SYM), "descargados")
