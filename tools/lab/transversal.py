"""Dos ideas que no caben en el catálogo (miran varias monedas a la vez o la hora del reloj):
 1) Momentum transversal (Liu, Tsyvinski y Wu 2022): cada semana, comprar las 3 monedas más fuertes y vender las 3 más flojas (neutral al mercado).
 2) Horas 21-23 UTC (Padysak y Vojtko 2022): comprar BTC a las 21:00 y vender a las 23:00 todos los días; y todas las horas, para ver el ruido.
Uso: python3 transversal.py carpeta_datos_largo"""
import json, sys, numpy as np
D = sys.argv[1]; MAJ = ["BTC", "ETH", "SOL"]; CTRL = "XRP,LTC,DOGE,ADA,DOT,NEAR,LINK,AVAX,BCH,XMR".split(","); ALL = MAJ + CTRL
Y = [1667260800e3, 1702771200e3, 1734393600e3, 1765929600e3, 2e12]
RAW = {c: np.array(json.load(open(f"{D}/{c}_1h.json"))) for c in ALL}
T = np.arange(max(a[0, 0] for a in RAW.values()), min(a[-1, 0] for a in RAW.values()) + 1, 36e5)
P = np.array([RAW[c][np.clip(np.searchsorted(RAW[c][:, 0], T, side="right") - 1, 0, None), 4] for c in ALL])   # cierre de cada hora
CT = T + 36e5   # hora real del cierre
COM = 0.0007    # entrada o salida: comisión a mercado 0,05 % + deslizamiento 0,02 %
def años(t, r): return [r[(t >= Y[i]) & (t < Y[i + 1])] for i in range(4)]
def linea(lab, t, r, ppa):
    eq = np.cumsum(r); dd = (eq - np.maximum.accumulate(eq)).min()
    print(f"{lab:<46} {100*r.mean():+.3f} % por periodo · t {r.mean()/r.std()*len(r)**.5:+.1f} · Sharpe {r.mean()/r.std()*ppa**.5:+.2f} · bache {100*dd:.0f} % · años " + " ".join(f"{100*x.sum():+.0f} %" for x in años(t, r)))
def xs(form, reb, salto=0, m=3, lado=0, ids=range(len(ALL)), com=COM, desfase=0):
    ids = list(ids); p = P[ids]; idx = np.flatnonzero((CT // 36e5 - desfase) % (reb * 24) == 0); idx = idx[idx >= (form + salto) * 24]; w0 = np.zeros(len(ids)); r = []; t = []
    for i, j in zip(idx[:-1], idx[1:]):
        g = p[:, i - salto * 24] / p[:, i - (form + salto) * 24] - 1; o = np.argsort(g); w = np.zeros(len(ids))
        if lado >= 0: w[o[-m:]] += 1 / m
        if lado <= 0: w[o[:m]] -= 1 / m
        x = p[:, j] / p[:, i] - 1; r.append(w @ x - com * np.abs(w - w0).sum()); t.append(CT[i]); w0 = w * (1 + x)
    return np.array(t), np.array(r)
if __name__ == "__main__":
    print("1) Momentum transversal, 13 monedas, 3 fuertes menos 3 flojas (comisión incluida; sin financiación)")
    for reb in (1, 7):
        for form in (3, 7, 14, 21, 28, 56): linea(f"  mira {form} días, cambia cada {reb}", *xs(form, reb), 365 / reb)
    print("  Día y hora del cambio semanal (mira 21 y 28): Sharpe de los 7 días")
    for form in (21, 28): print("   ", form, [round(float((lambda r: r.mean() / r.std() * 52 ** .5)(xs(form, 7, desfase=24 * q)[1])), 2) for q in range(7)])
    print("2) Comprar a las H:00 UTC y vender 2 h después, cada día (largo; neto a mercado y bruto)")
    h = ((CT // 36e5) % 24).astype(int); n = P.shape[1]
    for lab, ids in (("BTC", [0]), ("grandes", [0, 1, 2]), ("control", range(3, 13))):
        B = []
        for H in range(24):
            i = np.flatnonzero(h[:n - 2] == H); r = np.mean([P[q][i + 2] / P[q][i] - 1 for q in ids], 0); B.append((r.mean(), r.mean() / r.std() * len(r) ** .5, [x.mean() for x in años(CT[i], r)]))
        o = np.argsort([-abs(b[1]) for b in B]); b = B[21]
        print(f"  {lab}: 21-23 h bruto {100*b[0]:+.3f} % (t {b[1]:+.1f}), neto {100*(b[0]-2*COM):+.3f} % · años bruto " + " ".join(f"{100*x:+.3f}" for x in b[2]) + " · las más extremas: " + ", ".join(f"{H}h {100*B[H][0]:+.3f} % (t {B[H][1]:+.1f})" for H in o[:4]))
