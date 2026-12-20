"""¿Y si G y H no tuvieran ventaja de verdad? Reparto de riesgo entre estrategias, a precio de mercado, en dos mundos:
 - «como salió»: las operaciones tal cual; - «G y H sin ventaja»: se les resta su media (misma oscilación, ganancia cero).
Uso: python3 peso_estrategias.py carpeta_datos_largo"""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open("cartera_real.py").read())
CFG2 = [("ACTUAL 3/3/3 + K 2", .03, .03, .03, .02), ("2/2/2 + K 0,7", .02, .02, .02, .007), ("2/2/2 + K 0,5 (propuesta)", .02, .02, .02, .005), ("1/1/2 + K 0,7", .01, .01, .02, .007), ("1/1/2 + K 0,5", .01, .01, .02, .005),
        ("1/1/1 + K 0,5", .01, .01, .01, .005), ("1/1/1 + K 0,7", .01, .01, .01, .007), ("0/0/2 + K 0,7", 0, 0, .02, .007)]
ORIG = CAM; m = {s: np.mean([x[2] for x in ORIG if x[3] == s]) for s in "GHI"}
for mundo, quita in (("COMO SALIÓ", ""), ("G y H SIN VENTAJA", "GH"), ("G, H e I SIN VENTAJA", "GHI")):
    CAM = [(a, b, r - (m[s] if s in quita else 0), s, c, p) for a, b, r, s, c, p in ORIG]; print(mundo)
    for lab, g, h, i, k in CFG2:
        rk = {"G": g, "H": h, "I": i, "K": k}; x = mtm(rk, 99); y = mtm(rk, 99, Y1)
        print(f"  {lab:<28} 4 años ×{1+x[0]/100:6.1f} · bache {x[1]:6.1f} % · anual/bache {((1+x[0]/100)**(1/4.0)-1)*100/-x[1]:4.1f} | último año {y[0]:+5.0f} % bache {y[1]:6.1f} %")
