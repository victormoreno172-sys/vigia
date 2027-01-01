"""Viernes 1 ene 2027: correlación entre estrategias y operaciones a la vez.
¿Cuánto riesgo se acumula cuando las monedas giran juntas, y protege más un tope por DIRECCIÓN que uno por número?
Reutiliza las operaciones (EV) y su camino diario a precio de mercado (CAM) de cartera_real.py.
Reglas fijadas ANTES de mirar (riesgo G/H/I 3 %, K 2 %, freno −20 %, sin parada, a precio de mercado):
  A  sin límite (lo actual)
  B  K máx. 5 abiertas (lo de antes)
  C  K máx. 5 en la misma dirección (5 largos + 5 cortos como mucho)
  D  K máx. 3 en la misma dirección
  E  riesgo NETO de dirección de toda la cartera (G/H/I/K; largos − cortos) ≤ 10 % del saldo
  F  igual con ≤ 6 %
Uso: python3 riesgo_conjunto.py carpeta_datos_largo"""
import sys, time, numpy as np
src = open("cartera_real.py").read()
parte1 = src.split("now = time.time()")[0]
parte2 = src.split("# 18 dic 2026")[1].split("def mtm")[0]
exec(parte1); exec("#" + parte2)

DIR = []
for x in CAM:
    t0, t1, r, sid, c, cam = x
    a = [e for e in EV if e[3] == sid and e[4] == c and abs(e[0] + (240 if sid == "K" else CART[sid][2]) * 6e4 - t0) < 1][0][0]
    DIR.append({"G": -1, "H": -1, "I": 1}.get(sid) or int(KSG[c][a]))
CAMD = [x + (d,) for x, d in zip(CAM, DIR)]

# ---------- 1. correlación diaria entre estrategias (R cerrados por día, y cambio diario a mercado) ----------
D0 = int(min(x[0] for x in CAMD) // 864e5); D1 = int(max(x[1] for x in CAMD) // 864e5) + 1
ser = {s: np.zeros(D1 - D0 + 1) for s in "GHIK"}
for t0, t1, r, sid, c, cam, d in CAMD:
    prev = 0.0
    for day in sorted(cam): ser[sid][day - D0] += cam[day] - prev; prev = cam[day]
    ser[sid][int(t1 // 864e5) + 1 - D0] += r - prev
print("1) Correlación diaria de resultados (R a precio de mercado, 4 años, sin ponderar):")
S = "GHIK"; M = np.corrcoef([ser[s] for s in S])
print("      " + "".join(f"{s:>7}" for s in S))
for i, s in enumerate(S): print(f"   {s}  " + "".join(f"{M[i, j]:7.2f}" for j in range(4)))
W = lambda v: np.add.reduceat(v, np.arange(0, len(v), 30))
M30 = np.corrcoef([W(ser[s]) for s in S]); print("   mensual G-K %.2f  H-K %.2f  I-K %.2f  G-H %.2f" % (M30[0, 3], M30[1, 3], M30[2, 3], M30[0, 1]))

# ---------- 2. operaciones de K a la vez (sin límite) ----------
kk = [x for x in CAMD if x[3] == "K"]; n_ab = []; neto = []; mism = []
for day in range(D0, D1):
    t = day * 864e5; ab = [x for x in kk if x[0] <= t < x[1]]
    n_ab.append(len(ab)); s = sum(x[6] for x in ab); neto.append(s); mism.append(max(sum(1 for x in ab if x[6] > 0), sum(1 for x in ab if x[6] < 0)))
n_ab = np.array(n_ab); mism = np.array(mism); neto = np.abs(np.array(neto))
print(f"\n2) K sin límite, días con N abiertas: media {n_ab.mean():.1f}; ≥6 el {np.mean(n_ab >= 6) * 100:.0f} % de los días; ≥10 el {np.mean(n_ab >= 10) * 100:.0f} %; máximo {n_ab.max()}")
print(f"   en la MISMA dirección: media {mism.mean():.1f}; ≥6 el {np.mean(mism >= 6) * 100:.0f} %; ≥10 el {np.mean(mism >= 10) * 100:.0f} %. Dirección neta |largos−cortos| media {neto.mean():.1f}")
# ¿las K que abren el mismo día en la misma dirección salen juntas? resultado medio según cuántas abrieron con ella (±1 día, misma dirección)
grp = []
for x in kk:
    m = sum(1 for y in kk if y is not x and y[6] == x[6] and abs(y[0] - x[0]) <= 864e5)
    grp.append((m, x[2]))
grp = np.array(grp)
for lo, hi, lab in ((0, 0, "sola"), (1, 2, "con 1-2 más"), (3, 5, "con 3-5 más"), (6, 99, "con 6+ más")):
    m = (grp[:, 0] >= lo) & (grp[:, 0] <= hi)
    if m.sum(): print(f"   K que entra {lab:<12} (misma dirección, ±1 día): {m.sum():4d} ops, media {grp[m, 1].mean():+.2f} R, acierto {np.mean(grp[m, 1] > 0) * 100:.0f} %")

# ---------- 3. reglas de tope ----------
RISK = {"G": .03, "H": .03, "I": .03, "K": .02}
def admite(regla, x, op, bal):
    sid, d = x[3], x[6]
    if any(y[0][3:5] == x[3:5] for y in op): return False
    if regla == "A": return True
    if regla == "B": return sid != "K" or sum(1 for y in op if y[0][3] == "K") < 5
    if regla in "CD":
        lim = 5 if regla == "C" else 3
        return sid != "K" or sum(1 for y in op if y[0][3] == "K" and y[0][6] == d) < lim
    lim = .10 if regla == "E" else .06
    net = sum(y[1] * y[0][6] for y in op) / bal
    return abs(net + d * RISK[sid]) <= lim + 1e-9 or abs(net + d * RISK[sid]) < abs(net)
def mtm2(regla, desde=0, hasta=9e15, freno=True):
    ev = sorted([x for x in CAMD if desde <= x[0] < hasta], key=lambda x: x[0]); bal = pk = pkc = 1.0; dd = 0.0; op = []; i = 0; n = 0; eqs = []
    for day in range(int(ev[0][0] // 864e5), int(max(x[1] for x in ev) // 864e5) + 2):
        while True:
            te = ev[i][0] if i < len(ev) else 9e15; tc = min([x[0][1] for x in op], default=9e15)
            if min(te, tc) > day * 864e5: break
            if tc <= te:
                x = min(op, key=lambda x: x[0][1]); op.remove(x); bal += x[0][2] * x[1]; pkc = max(pkc, bal)
            else:
                x = ev[i]; i += 1
                if not admite(regla, x, op, bal): continue
                op.append((x, bal * RISK[x[3]] * (0.5 if freno and bal / pkc - 1 <= -0.20 else 1))); n += 1
        eq = bal + sum(x[5].get(day, 0.0) * s for x, s in op); pk = max(pk, eq); dd = min(dd, eq / pk - 1); eqs.append(eq)
    eqs = np.array(eqs); r = np.diff(np.log(np.maximum(eqs, 1e-9)))
    return n, (eqs[-1] - 1) * 100, dd * 100, r.mean() / r.std() * np.sqrt(365) if r.std() else 0
now = time.time() * 1000; Y1 = now - 365 * 86400e3; T0 = min(x[0] for x in CAMD)
cortes = [T0 + k * 365 * 86400e3 for k in range(4)] + [9e15]
NOM = {"A": "sin límite (actual)", "B": "K máx. 5 en total", "C": "K máx. 5 misma dirección", "D": "K máx. 3 misma dirección", "E": "neto de dirección ≤ 10 %", "F": "neto de dirección ≤ 6 %"}
print("\n3) Reglas (G/H/I 3 %, K 2 %, freno −20 %, sin parada, a precio de mercado). Sharpe diario anualizado.")
for g in "ABCDEF":
    a = mtm2(g); y = mtm2(g, Y1)
    años = [mtm2(g, cortes[k], cortes[k + 1]) for k in range(4)]
    inis = [mtm2(g, T0 + o * 86400e3)[2] for o in (15, 30, 60, 90)]
    print(f" {g} {NOM[g]:<26} 4 años: {a[0]:4d} ops bache {a[2]:6.1f} % Sharpe {a[3]:.2f} | último año {y[1]:+7.0f} % bache {y[2]:6.1f} % | "
          f"por año Sharpe {' '.join(f'{b[3]:.2f}' for b in años)} bache {' '.join(f'{b[2]:.0f}' for b in años)} | bache empezando +15/30/60/90 d: {' '.join(f'{v:.0f}' for v in inis)}")

# ---------- 4. vecinos y prueba de suerte (quitar las mismas K al azar) ----------
import random
def admiteN(N):
    def f(regla, x, op, bal):
        if any(y[0][3:5] == x[3:5] for y in op): return False
        return x[3] != "K" or sum(1 for y in op if y[0][3] == "K" and y[0][6] == x[6]) < N
    return f
base = admite
print("\n4) Vecinos K máx. N en la misma dirección:")
for N in (2, 3, 4, 6, 8):
    admite = admiteN(N); a = mtm2("X"); años = [mtm2("X", cortes[k], cortes[k + 1]) for k in range(4)]
    print(f"   N={N}: {a[0]:4d} ops bache {a[2]:6.1f} % Sharpe {a[3]:.2f} | por año {' '.join(f'{b[3]:.2f}' for b in años)}")
admite = admiteN(3); nD = mtm2("X")[0]; nA = len(CAMD)
p = 1 - (nD - sum(1 for x in CAMD if x[3] != "K")) / sum(1 for x in CAMD if x[3] == "K")
random.seed(1); sh = []; dds = []
for rep in range(200):
    quita = {id(x) for x in CAMD if x[3] == "K" and random.random() < p}
    def admite(regla, x, op, bal, q=quita): return id(x) not in q and not any(y[0][3:5] == x[3:5] for y in op)
    b = mtm2("X"); sh.append(b[3]); dds.append(b[2])
admite = admiteN(3); d = mtm2("X")
print(f"   Azar (quitar K con prob. {p:.2f}, 200 veces): Sharpe medio {np.mean(sh):.2f} (máx {np.max(sh):.2f}), bache medio {np.mean(dds):.1f} %. D real: Sharpe {d[3]:.2f}, bache {d[2]:.1f} %."
      f" Lo iguala el {np.mean(np.array(sh) >= d[3]) * 100:.1f} % en Sharpe y el {np.mean(np.array(dds) >= d[2]) * 100:.1f} % en bache.")
