# Laboratorio del analista (Vigía)

- `datos.py carpeta [días]` — baja de Kraken (público) velas de 15 min y financiación de BTC, ETH y SOL.
- `estrategias.py` — catálogo de estrategias de libros y estudios convertidas en reglas exactas. Para probar una idea nueva, se añade aquí con `@reg(...)`.
- `examen.py carpeta salida.json` — examen de un año: comisiones, 4 meses reservados, 3 monedas y ajustes vecinos. ✅ = aprueba.
- `datos_largo.py carpeta` — baja todas las velas de 1 h desde dic 2022 (4 años).
- `inventar.py carpeta_larga salida.json` — buscador de estrategias nuevas: busca en años 1-2, valida en el 3 y examina en el 4.
- `revision.py carpeta_larga salida.json` — cómo va la cartera de la app (G, H, I, J; C y D apagadas) en 30, 90, 365 días y 4 años, y el resultado de la cartera del último año.
- La nota diaria va en `informes/ultimo.json` (y una copia con fecha). Al subirla, la app la enseña sola.

Cartera activa (estudio de 4 años): G corto tras calma 4 h (stop 2 ATR, objetivo 6, máx. 30 velas); H corto tras caída brusca 1 h (1,5/3, 48 velas); I largo ruptura de 100 velas con vela >2 ATR 4 h (1/1, 30 velas); J largo calma 1 h + BTC >2 % en 24 h (1,5/3, 48 velas). Riesgo 0,5 % por operación en fase de prueba (hasta 30 operaciones reales). J apagada desde el 16 dic 2026: en 10 monedas nuevas (fuera_muestra.py) perdió los 4 años; G +0,04, H −0,05, I −0,02 fuera de muestra → ventaja no demostrada.
- `fuera_muestra.py carpeta_larga XRP,LTC,...` — prueba la cartera en monedas que no se usaron para buscarla (descárgalas antes con datos_largo.py carpeta XRP,LTC,…).

Reglas del analista: no se cambia una estrategia por un mal mes (se juzga con 20+ operaciones); una estrategia nueva entra solo si aprueba el examen completo; si una activa da negativo en 90 días con 20+ operaciones y también pierde en el año, se propone apagarla.
