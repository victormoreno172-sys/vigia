# Laboratorio del analista (Vigía)

- `datos.py carpeta [días]` — baja de Kraken (público) velas de 15 min y financiación de BTC, ETH y SOL.
- `estrategias.py` — catálogo de estrategias de libros y estudios convertidas en reglas exactas. Para probar una idea nueva, se añade aquí con `@reg(...)`.
- `examen.py carpeta salida.json` — examen de un año: comisiones, 4 meses reservados, 3 monedas y ajustes vecinos. ✅ = aprueba.
- `datos_largo.py carpeta` — baja todas las velas de 1 h desde dic 2022 (4 años).
- `inventar.py carpeta_larga salida.json` — buscador de estrategias nuevas: busca en años 1-2, valida en el 3 y examina en el 4.
- `cartera_real.py carpeta_larga` — la cartera REAL con las reglas de la app: riesgo de cada estrategia sobre el saldo, operaciones a la vez (K máx. 5, una por moneda), freno −20 % y parada −35 %; prueba varios niveles de riesgo. Es la cifra que vale para decidir el riesgo (la de revision.py es orientativa: 1 % y sin límites).
- `revision.py carpeta_larga salida.json` — cómo va la cartera de la app (G, H, I, J; C y D apagadas) en 30, 90, 365 días y 4 años, y el resultado de la cartera del último año.
- La nota diaria va en `informes/ultimo.json` (y una copia con fecha). Al subirla, la app la enseña sola.

Cartera activa: K Ichimoku 4 h en 13 monedas (BTC, ETH, SOL, XRP, LTC, DOGE, ADA, DOT, NEAR, LINK, AVAX, BCH, XMR), sale con el cruce contrario o stop 2,5 ATR, riesgo 2 %, máx. 5 abiertas (desde el 16 dic 2026; SIN límite desde el 17 dic 2026 por decisión de Bictor, avisado de que el bache simulado sube de −38 % a −53 %). Estudio de 4 años: G corto tras calma 4 h (stop 2 ATR, objetivo 6, máx. 30 velas); H corto tras caída brusca 1 h (1,5/3, 48 velas); I largo ruptura de 100 velas con vela >2 ATR 4 h (stop 2 ATR, objetivo 8 ATR, 30 velas; antes 1/1 — cambiado el 16 dic 2026 tras gestion.py: dentro +0,60 los 4 años, fuera de muestra +0,14 con 7/10 monedas); J largo calma 1 h + BTC >2 % en 24 h (1,5/3, 48 velas). Riesgo de G, H, I: 3 % por operación (decisión de Bictor, 16 dic 2026). Freno al −20 % (medio riesgo), parada al −35 %. J apagada desde el 16 dic 2026: en 10 monedas nuevas (fuera_muestra.py) perdió los 4 años; G +0,04, H −0,05, I −0,02 fuera de muestra → ventaja no demostrada.
- `fuera_muestra.py carpeta_larga XRP,LTC,...` — prueba la cartera en monedas que no se usaron para buscarla (descárgalas antes con datos_largo.py carpeta XRP,LTC,…).

Reglas del analista: no se cambia una estrategia por un mal mes (se juzga con 20+ operaciones); una estrategia nueva entra solo si aprueba el examen completo; si una activa da negativo en 90 días con 20+ operaciones y también pierde en el año, se propone apagarla.

## Otros mercados (dic 2026)
- Datos: workflow «Datos de mercados» (cada lunes) baja historia diaria larga (Yahoo; Stooq bloquea a GitHub) a la rama `datos` (carpeta mercados/: ORO, PLATA, COBRE, SP500, NASDAQ, DOW, DAX, IBEX, EURUSD, GBPUSD, USDJPY, PETROLEO, GAS, BTC).
- `otros.py carpeta_mercados` — clásicos con su salida propia en 2000-2009 / 2010-2017 / 2018-hoy.
- Resultado: Tortugas 55/20 solo largos en ORO/PLATA/COBRE ganan en los 3 periodos (+0,65 por operación) y RSI-2 de Connors en SP500/NASDAQ/DOW también (+0,11). PERO en los perpetuos de Kraken los largos pagan financiación (oro ≈16 %/año, plata ≈26 %, S&P ≈13 %): con ella, Tortugas en oro −0,31 y plata −0,10; Connors S&P +0,03, Nasdaq +0,08. Solo tendrían sentido con un producto sin financiación (ETF/ETC en un bróker), no en Kraken.

- `gestion.py carpeta_larga` — estudio de la gestión de cada operación: rejilla stop × objetivo, stop a la entrada, cierre parcial, stop que persigue (Chandelier) y tiempo máximo. Resultado (16 dic 2026): G bien como está (2/6); H bien (1,5/3; cerrar la mitad a +1 baja el bache de −10,5 a −8 a cambio de algo menos de media); I mucho mejor con 2/8 que con 1/1.

## Corto plazo (16 dic 2026)
- `datos_largo.py carpeta MONEDAS 15m` baja 4 años de velas de 15 min (144.000 por moneda).
- `inventar_corto.py carpeta salida.json` — buscador intradía (15 y 30 min) con condiciones de sesión (Asia/Londres/Nueva York), VWAP del día, máximo/mínimo de ayer y rango de las 2 primeras horas, entrada con orden límite.
- Resultado: 18.816 combinaciones; 82 pasan años 1-2, 13 el año 3, 3 el año 4… y las 3 PIERDEN en las 10 monedas de control (−0,09 a −0,23; 1-2 de 10 en positivo). Conclusión: no hay ventaja de corto plazo con estas herramientas; una cartera «agresiva» de operaciones diarias perdería dinero. Repetir la búsqueda una vez al mes.

## Catálogo grande de indicadores (16 dic 2026)
- `catalogo.py` (51 indicadores/estrategias populares: medias, Hull, KAMA, SAR, Ichimoku, Aroon, Vortex, MACD, TRIX, STC, Elder, regresión, momentum de series temporales, voto de 10 indicadores tipo CTREND, RSI, estocástico, StochRSI, Williams, CCI, MFI, Último, Awesome, Fisher, Connors RSI, Laguerre, WaveTrend, Squeeze Momentum, %B, z-score, OBV, CMF, fuerza de Elder, VWAP, pivotes, Fibonacci, velas…) y `examen_catalogo.py` (4 años en grandes + 10 de control; 1 h, 4 h, 1 día; salidas fijas o con la señal contraria).
- Resultado: 544 combinaciones, 56 aprueban. Lo que funciona de forma general es SEGUIR LA TENDENCIA saliendo con la señal contraria (lo mismo que dicen los estudios de momentum de series temporales). El mejor: Ichimoku en 4 h (cruce Tenkan/Kijun por encima/debajo de la nube, sale con el cruce contrario, stop 2,5 ATR): grandes +0,85 por operación los 4 años, control +0,43 con 10/10 monedas en positivo; robusto con periodos ×0,7/×1,4 y stops 2–3,5 ATR. Dura de media 12 días; la financiación no le afecta. Los osciladores de reversión (RSI 30/70, estocástico, CCI, Williams, WaveTrend…) NO funcionan.
- `tendencia.py carpeta` — robustez y cartera del seguimiento de tendencia en 13 monedas. Cartera Ichimoku 13 monedas: con 1 % y máx. 5 abiertas, bache −27 %; con 3 % y máx. 5, bache −63 % (demasiado).

## Riesgo real de la cartera (17 dic 2026, cartera_real.py)
- Con el riesgo actual (G/H/I 3 %, K 2 % máx. 5) la app habría tocado la PARADA del −35 % dos veces: agosto 2024 y mayo 2026 (peor bache −36 %; sin parada −38 %). Solo K al 2 % con máx. 5 también la toca (−35 %): las 13 monedas giran a la vez y K encadena rachas de hasta −23 R.
- G/H/I 2 % + K 1 % máx. 5: peor bache −28,6 % en 4 años, sin parada; último año +127 %. G/H/I 2 % + K 1,5 %: −31,4 %. G/H/I 1,5 % + K 1 %: −26,3 %. Propuesta: G/H/I 2 % y K 1 %.
- Con máx. 5, K coge las 5 primeras monedas que giran: media +0,52 en 4 años, +0,32 en el último año (con 13 abiertas +0,39).

## Ideas del catálogo 17 dic 2026 (examen_catalogo, 36 combinaciones)
- DMI de Wilder (+DI/−DI con ADX>20): no aprueba en nada.
- Heikin-Ashi (2 velas sin mecha tras cambio): solo 1 día con salida 1,5/3 (+0,17; control +0,03, 7/10) → flojo, no.
- Canal de Keltner (EMA 20 ± 2 ATR, cierre fuera): aprueba en 1 h X (+0,23, control +0,06 9/10, 5,4/sem), 4 h T y L (+0,13/+0,18, control 8/10), 1 día T y R. 4 h X da +0,80 pero pierde el año 3. Es otra forma de seguir la tendencia, probablemente muy unida a K. Pendiente (viernes): correlación con K y si suma a la cartera o solo repite.
