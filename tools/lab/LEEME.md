# Laboratorio del analista (Vigía)

- `datos.py carpeta [días]` — baja de Kraken (público) velas de 15 min y financiación de BTC, ETH y SOL.
- `estrategias.py` — catálogo de estrategias de libros y estudios convertidas en reglas exactas. Para probar una idea nueva, se añade aquí con `@reg(...)`.
- `examen.py carpeta salida.json` — examen de un año: comisiones, 4 meses reservados, 3 monedas y ajustes vecinos. ✅ = aprueba.
- `revision.py carpeta salida.json` — cómo van las estrategias de la app (C, D) y las de observación en 30, 90 y 365 días.
- La nota diaria va en `informes/ultimo.json` (y una copia con fecha). Al subirla, la app la enseña sola.

Reglas del analista: no se cambia una estrategia por un mal mes (se juzga con 20+ operaciones); una estrategia nueva entra solo si aprueba el examen completo; si una activa da negativo en 90 días con 20+ operaciones y también pierde en el año, se propone apagarla.
