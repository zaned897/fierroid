# Soporte regulable de la antena RFID, v0 (#215, E1-M4)

Soporte para la antena del lector FDX-B, que la deja a la altura de la oreja del animal. Se ajusta en pasos de 5 cm, se fija al poste o a la tabla de la manga **sin soldar** y **no toca la báscula**. Es un **v0 de envolventes**: cada pieza se modela con su tamaño exterior y los tubos con sus cuatro paredes. Los barrenos y la tornillería están en el plano, no en el modelo.

- **Autor:** Arturo Rdz · **Owner en el plan:** Miguel · **Fecha:** 2026-12-02
- **Depende de:** #213 (relevamiento de la manga), que da las alturas mínima y máxima reales de la oreja. **Mientras no esté, el rango es un supuesto** (ver abajo).

## Archivos

| Archivo | Qué es |
|---|---|
| `soporte-v0.step` | STEP AP214 en mm con 21 sólidos con nombre. La antena está en la posición del modelo (centro a 1,200 mm). |
| `soporte-v0.pdf` | Plano A3: vista frontal (antena en la posición más baja y, punteada, en la más alta, más los 13 barrenos), lateral y superior, acotadas en mm. |
| `soporte-v0.SLDPRT` | Archivo nativo de SOLIDWORKS 2025, importado del STEP. |
| `importacion-solidworks.png` | Evidencia: el STEP en SOLIDWORKS Premium 2025 SP5.0 con *Import Diagnostics* en 0 caras defectuosas y 0 huecos, más los 21 sólidos. |
| `soporte_v0.py` | Genera el STEP y el PDF desde una sola tabla de medidas. Revisa, en **cada una** de las 13 alturas, que ninguna pieza choque, que el carro no se salga del mástil y que no alcance las placas de fijación; si algo falla, se detiene con error. Requiere matplotlib. |

**Con qué se hizo:** el STEP lo escribe el script en Python 3.13 y el PDF se dibuja con matplotlib 3.11. Después se abrió en SOLIDWORKS Premium 2025 SP5.0: importó los 21 sólidos en MMGS, con 0 caras defectuosas y 0 huecos, y se guardó como `.SLDPRT`.

## Rango de altura (supuesto hasta #213)

| Concepto | Valor | Origen |
|---|---|---|
| Centro de la antena, mínimo | **900 mm** | Supuesto: un becerro de 3 a 7 meses mide alrededor de 1,000 mm a la cruz, y con la cabeza en la manga la oreja queda cerca o abajo de ese nivel |
| Centro de la antena, máximo | **1,500 mm** | Supuesto: vaca o toro adulto |
| Pasos | 50 mm, **13 posiciones** | Criterio del issue |

Cuando #213 dé las alturas reales, se cambian `ALTURA_MIN` y `ALTURA_MAX` en `soporte_v0.py` y se corre `python3 soporte_v0.py`. El mástil, los barrenos y el plano se recalculan solos, y el script vuelve a comprobar que no haya choques en todo el rango.

## Cómo funciona

1. **Mástil:** PTR de 50 × 50 × 2 mm galvanizado, de 1,200 mm, con 13 barrenos pasantes de Ø11 a cada 50 mm, de 900 a 1,500 mm del piso. Su parte baja queda a 600 mm del piso de la báscula, sin tocarla.
2. **Fijación sin soldar:** dos placas de acero de 120 × 100 × 6 mm, a 650 y 1,750 mm, quedan fuera del recorrido del carro. Cada placa se atornilla al mástil y luego al poste de la manga:
   - **Poste de tubo:** con 2 abrazaderas en U M10 por placa.
   - **Poste o tabla de madera:** con 4 tornillos carroceros M10 pasantes por placa.
3. **Carro regulable:** PTR de 60 × 60 × 3 mm, de 150 mm, que abraza al mástil con 2 mm de holgura por lado. Tiene un barreno Ø11 al centro. Se fija con un **pasador Ø10 con seguro tipo R**.
4. **Antena:** va sobre una placa porta-antena de HDPE de 460 × 200 × 12 mm, atornillada al carro con 4 remaches-tuerca M8. Entre la placa y la antena hay **4 silentblocks M8 de Ø25 × 20 mm** que absorben los golpes.
5. **Defensa:** lámina de **UHMW-PE** de 460 × 660 × 10 mm, a 25 mm frente a la antena, sobre 4 separadores M8 de 95 mm que pasan por fuera de los bordes de la antena.

**Para cambiar la altura:** se quita el seguro, se saca el pasador, se sube o baja el carro con la antena hasta el barreno deseado y se vuelve a meter el pasador con su seguro. No se necesita herramienta. Saliente total desde la cara del poste: **178 mm**.

## Protección de la antena contra golpes

- **Defensa de UHMW-PE de 10 mm** enfrente, 30 mm más grande que la antena por cada lado. Recibe el golpe del cuerno, la cabeza o la pezuña antes que la antena. Es plástico, así que no estorba la lectura a 134.2 kHz.
- **Nada metálico entre la antena y el animal.** El metal cerca de una antena de baja frecuencia le quita alcance. Por eso la placa porta-antena es de HDPE y la defensa de UHMW. Lo metálico (mástil y carro) queda **detrás** de la antena.
- **Silentblocks de hule:** si el golpe pasa la defensa, la antena se mueve unos milímetros en lugar de romperse.
- **Aire de 25 mm** entre la defensa y la antena: un golpe que flexione la defensa no llega a la antena.
- Si la defensa se daña, se cambia sola (4 tuercas) sin tocar la antena.

## Materiales y tornillería (por soporte)

| # | Pieza | Medida | Cant. |
|---|---|---|---|
| 1 | PTR galvanizado (mástil) | 50 × 50 × 2 mm, L = 1,200 mm, 13 barrenos Ø11 a cada 50 mm | 1 |
| 2 | PTR (carro) | 60 × 60 × 3 mm, L = 150 mm, 1 barreno Ø11 pasante al centro | 1 |
| 3 | Placa de acero (fijación) | 120 × 100 × 6 mm | 2 |
| 4 | Abrazadera en U con tuercas y rondanas (poste de tubo) | M10, para el diámetro del poste (**medir en #213**) | 4 |
| 4b | Tornillo carrocero con tuerca y rondana (poste o tabla de madera, en lugar del 4) | M10 × (espesor + 20 mm) | 8 |
| 5 | Tornillo, tuerca y rondana de presión (placa de fijación al mástil) | M8 × 70 | 4 |
| 6 | Pasador (perno clevis) con seguro tipo R | Ø10 × 80 mm | 1 (+1 de repuesto) |
| 7 | Remache-tuerca (carro) y tornillo | M8 + M8 × 25 | 4 |
| 8 | Placa porta-antena de HDPE | 460 × 200 × 12 mm | 1 |
| 9 | Silentblock (amortiguador de hule) macho-macho | M8, Ø25 × 20 mm | 4 |
| 10 | Varilla roscada con tuercas y rondanas (separadores de la defensa) | M8 × 130 mm | 4 |
| 11 | Tubo separador (sobre la varilla) | Ø int. 9 mm, L = 95 mm | 4 |
| 12 | Lámina de UHMW-PE (defensa) | 460 × 660 × 10 mm | 1 |

Toda la tornillería es de acero galvanizado o inoxidable, por la humedad, la orina y el lavado de la manga. Fabricar y probar el prototipo es la tarea E1-M5 (fuera de alcance).

## Supuestos y preguntas abiertas

1. **Alturas de la oreja (#213):** el rango de 900 a 1,500 mm es un supuesto. Hay que confirmarlo con el relevamiento.
2. **Antena (#130):** ¿qué modelo de antena o lector se compró? Este v0 usa una envolvente de referencia de 400 × 600 × 50 mm y no conoce sus barrenos de montaje. Al saberlos, se ajustan la placa porta-antena y la posición de los silentblocks.
3. **Poste de la manga (#213):** ¿es tubo, y de qué diámetro, o es tabla? De eso depende si van abrazaderas en U o tornillos carroceros, y de qué medida.
4. **Distancia antena-oreja (electrónica):** la antena queda por fuera de los tubos de la manga, leyendo entre ellos. ¿El alcance del lector comprado (las referencias dicen 30 a 60 cm) llega al otro lado de la manga, o hay que acercar el soporte?
5. **Metal detrás de la antena (electrónica):** el mástil y el carro quedan 32 mm detrás de la antena (12 de HDPE + 20 de silentblock). ¿Es suficiente separación para no desintonizarla, o conviene más?

## Cumplimiento de los criterios

- [x] **Rango de altura en pasos de 5 cm:** de 900 a 1,500 mm, 13 posiciones. ⚠️ Que cubra el mínimo y el máximo **reales** de la manga depende de #213; el script se regenera con ellos.
- [x] **Sin soldar ni perforar la báscula:** se fija al poste con abrazaderas o tornillos, y ninguna pieza toca la báscula.
- [x] **STEP, PDF y README en la carpeta**, cada uno de 10 MB o menos (STEP 123 KB, PDF 65 KB, SLDPRT 128 KB).
- [x] **El PR solo toca `hardware/rfid-soporte/`.**
