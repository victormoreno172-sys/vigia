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

## Viernes 18 dic 2026: ejecución real, financiación, Keltner y bache a precio de mercado
- `ejecucion.py carpeta_larga` (K operación a operación con velas de 1 h) y parte nueva de `cartera_real.py` (bache A PRECIO DE MERCADO: cuenta lo latente, que es lo que se ve en Kraken; es más exigente que el de «solo al cerrar»).
- **Riesgo sin límite de K** (4 años; al cerrar / a mercado, sin parada): actual G/H/I 3 % + K 2 % → −53 % / −60 %, y con parada habría saltado el 08/02/2024. G/H/I 2 % + K 1 % SIN límite ya no vale (−36 % / −43 %): la propuesta del 17 dic era con máx. 5. Sí aguantan: 2 % + 0,7 % sin límite (−30 % / −33,5 %), 2 % + 0,5 % sin límite (−26 % / −29 %) y 2 % + 1 % con máx. 5 (−29 % / −34 %). Propuesta: G/H/I 2 % y K 0,5 % sin límite.
- **Retraso al entrar en K**: si Bictor tarda 1 h, la regla de la app (2 h o precio a más de 0,5 %) caduca el 49 % de las señales; esas habrían dado +0,34. Con la regla: 700 ops, +0,62, +432 R, Sharpe 1,30. Entrando a mercado con 1 h de retraso y el mismo stop: 966 ops, +0,51, +492 R, Sharpe 1,18. Diferencia +60 R con intervalo 90 % de −68 a +196 → NO demostrada, no se cambia. Entrar a mercado hasta 4 h tarde mantiene la ventaja (+0,51); desde 8 h baja a ≈ +0,4. Poner más margen manteniendo la orden al precio viejo es peor (se pierden las mejores).
- **Retraso al cerrar K** (con el stop puesto en Kraken): 0–24 h de retraso apenas cambia la media (+0,53 a +0,55). No hace falta madrugar.
- **Deslizamiento**: K aguanta 0,2 % en la entrada (+0,46) y 0,4 % (+0,40), 8/10 de control.
- **Financiación real hora a hora** (último año, K): de +0,39 a +0,37; largos +0,13 → +0,10. No es problema. El filtro de la app (0,005 %/h) solo quita 9 operaciones: muestra insuficiente para juzgarlo.
- **Keltner 4 h frente a K**: correlación 0,84 diaria, 0,89 mensual; peor año 3 y bache mucho mayor; mezclarlos no mejora (Sharpe 1,19 frente a 1,26). DESCARTADO: repite K.
- Ojo con revision.py: en K las operaciones aún abiertas cuentan con su ganancia latente. Hoy: 90 días +0,95 con ellas (57) y +0,64 solo cerradas (49); 30 días +0,10 y −0,49 (15 cerradas).
- Límites: velas de 1 h (no se ve la cola de órdenes), una sola historia de 4 años y G/H/I elegidas en parte con esos mismos años; los resultados de cartera simulados son optimistas.

## Sábado 19 dic 2026: tres ideas nuevas y prueba de suerte del examen
- Ideas añadidas a `catalogo.py` (36 combinaciones + 72 de ajustes vecinos): conjunto de canales de Donchian de 5 a 90 días con voto (inspirado en Zarattini, Pagani y Barbon 2025), Alligator de Bill Williams y retroceso a la Kijun dentro de la tendencia de K.
- **Donchian en conjunto**: aprueba en 1 h X, 4 h X, 1 día T y L, pero sus vecinos fallan en parte (4 h X ×1,4 y umbral 0,6 pierden el año 3). **Alligator**: 4 h X (+0,24; control +0,14) y 1 día L (+0,22; +0,15) aprueban con los periodos ×0,7 y ×1,4. **Retroceso a la Kijun**: 4 h X falla por poco (año 3 −0,01); 1 h X y 1 día L aprueban, pero sus vecinos no siempre. Con objetivo fijo en 1 h y 4 h (la versión con muchas operaciones) no ganan: NO hay «cartera rápida».
- `suma_cartera.py carpeta_larga` — ¿suma a K o la repite? + prueba de suerte (misma señal con las fechas desplazadas al azar). K sola: Sharpe 1,23, total/bache 5,8. Mezclas a partes iguales: Alligator 4 h 1,09 (correlación mensual 0,82), Alligator 1 día 1,20 (0,58), Donchian 1 día 1,11 (0,59), Donchian 4 h 1,01 (0,80). Ninguna mejora K → DESCARTADAS las tres.
- **OJO, el examen del catálogo es fácil de aprobar por suerte**: con fechas al azar aprueba entre el 7 y el 15 % de las veces, y de las 544 combinaciones del 16 dic aprobaron 56 (10 %), más o menos lo esperable por azar. Aprobar el examen NO demuestra ventaja. Desde hoy, además: la media real tiene que superar al 99 % de las versiones al azar en `suma_cartera.py` y mejorar a K.
- **K en la prueba de suerte**: +0,54 real frente a +0,13 de media al azar; solo la igualan 7 de 5.000 (0,14 %). Buena señal, pero K se eligió como la mejor de 544 combinaciones (muchas parecidas entre sí), así que la certeza real es menor que ese 0,14 %. Pendiente: pasar la misma prueba a G, H e I.
- **Riesgo, sensibilidad a la fecha de inicio** (recortando de 1 a 90 días, a precio de mercado): G/H/I 2 % + K 0,5 % sin límite da −28 a −32 % (ayer −29 %, hoy −32 %); con K 0,7 %, −33,5 a −35,4 % (demasiado justo); actual, −60 % siempre. La propuesta aguanta. La fecha en que salta la parada con el riesgo actual sí baila (hoy abril de 2023, ayer febrero de 2024): no fiarse de la fecha exacta.
- K hoy: 30 días −0,01 contando lo abierto; 16 cerradas −0,48 y 9 abiertas que suman +19 R (12 R de ellas, el corto de ETH del 7 de octubre).
