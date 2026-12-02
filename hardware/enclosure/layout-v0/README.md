# Layout interno v0 de la estación (#214, E0-M3)

Primera propuesta de cómo van acomodados el router, la Raspberry Pi, la fuente, los adaptadores RS485 y las borneras dentro del gabinete. Es un **v0 de envolventes**: cada pieza se modela como un prisma del tamaño de su caja exterior, no con su forma detallada. Sirve para decidir el acomodo y comprobar que cabe, antes de fabricar la placa (E1-M3) y detallar los pasacables (E1-M6).

- **Autor:** Arturo Rdz · **Revisa:** Miguel · **Fecha:** 2026-12-02
- **Depende de:** #212 / PR #223 (relevamiento de gabinetes). Si cambia el gabinete elegido, se regenera.

## Archivos

| Archivo | Qué es |
|---|---|
| `layout-v0.step` | Modelo neutro STEP AP214, en mm. 13 sólidos: 5 paredes del gabinete (sin puerta), la placa de montaje y las 7 piezas. Cada sólido lleva el nombre de la pieza. |
| `layout-v0.pdf` | Plano A3 con vista frontal (desde la puerta), superior y lateral derecha, acotadas en mm, más el cuadro de datos. |
| `layout-v0.SLDPRT` | Archivo nativo de SOLIDWORKS 2025 (pieza multicuerpo importada del STEP). Opcional según el issue; es el punto de partida para seguir modelando. |
| `importacion-solidworks.png` | Evidencia: el STEP abierto en SOLIDWORKS Premium 2025 SP5.0, con el diagnóstico de importación limpio y los 13 sólidos con su nombre. |
| `layout_v0.py` | Script que genera los dos archivos desde una sola tabla de medidas. Para corregir una medida, se cambia en `PIEZAS` y se corre `python3 layout_v0.py` (solo requiere matplotlib). |

**Con qué se hizo:** no se usó un CAD nativo. El STEP lo escribe el script, en Python 3.13; el PDF se dibuja con matplotlib 3.11. El STEP se revisó por estructura: caras orientadas hacia afuera, cada arista usada una vez en cada sentido, todas las referencias resueltas y texto ASCII. **Comprobado en SOLIDWORKS Premium 2025 SP5.0 (2026-12-02):** importa como pieza con *Solid Bodies (13)*, cada sólido con su nombre y unidades MMGS. *Import Diagnostics* reporta 0 caras defectuosas y 0 huecos entre caras (ver `importacion-solidworks.png`). El archivo nativo `layout-v0.SLDPRT` (opcional según el issue) se guardó desde esa importación.

## Gabinete usado

**Precision PST-3040-20P**, de poliéster, IP65, con medidas exteriores de 300 × 400 × 200 mm. Es la opción 1 de #212/#223. Se eligió el poliéster porque el router Tenda 4G03 tiene las antenas 4G internas y una caja de acero bloquearía la señal.

| Dato | Valor | Origen |
|---|---|---|
| Exterior (An × Al × Pr) | 300 × 400 × 200 mm | Ficha del fabricante |
| Placa de montaje | 286 × 310 mm | #223 (Intercompras). **Medir** |
| Espesor de pared | 3 mm | Supuesto |
| Espesor de placa | 3 mm, apoyada en el fondo | Supuesto |
| Medidas internas | `pendiente` | El fabricante no las publica |

## Acomodo (vista desde la puerta)

Las coordenadas (x, y) se miden desde la esquina inferior izquierda de la placa. Las medidas son ancho × alto × profundidad, en mm.

| Pieza | Posición (x, y) | Medidas | Origen de la medida |
|---|---|---|---|
| Router Tenda 4G (ref. 4G03) | (10, 174), arriba | 185 × 126 × 60 | Ficha 4G03 |
| Adaptador RS485 báscula (ref. Waveshare B) | (204.4, 210.5) | 71.6 × 86.5 × 27.4 | Ficha del distribuidor |
| Adaptador RS485 lector FDX-B (ref. Waveshare B) | (204.4, 112) | 71.6 × 86.5 × 27.4 | Ficha del distribuidor |
| Raspberry Pi 4 + carcasa | (75, 95) | 96 × 67 × 30 | **Supuesto**: placa 85.6 × 56.5 + 5 mm por lado; alto supuesto |
| Riel DIN TS-35 | (10, 37.5) | 266 × 35 × 7.5 | EN 60715 |
| Fuente 12 V (ref. Mean Well HDR-60-12), en el riel | (10, 10) | 52.5 × 90 × 55 | Hoja de datos |
| Borneras + fusible, en el riel | (75, 30) | 100 × 50 × 45 | **Supuesto**: reserva de diseño |

Por qué va así:
- **El router va arriba:** es la pieza más grande y la que más calor da, y el calor sube. Arriba también queda lo más lejos posible de los cables de potencia.
- **Riel DIN abajo, junto a la compuerta inferior:** la alimentación y las borneras quedan cerca de donde entran los cables. Así no cruzan la placa.
- **RS485 a la derecha y en columna:** quedan cerca de los puertos USB de la Raspberry Pi y del lado por donde bajan los cables de la báscula y del lector.
- **Raspberry Pi al centro**, con los puertos USB y Ethernet hacia la derecha (RS485 y router) y el borde de la microSD hacia la izquierda.

## Espacio libre

| Concepto | Valor |
|---|---|
| Área de la placa | 286 × 310 = 88,660 mm² |
| Área ocupada (huellas en vista frontal, incluido el riel) | 55,896 mm² |
| **Espacio libre en placa** | **37.0 %** (criterio del issue: ≥ 30 %) |
| Pieza más alta | Llega a Z = 68.5 mm (fuente sobre el riel) |
| Libre hasta la puerta | 131.5 mm, para curvas de cable y prensaestopas |

El script calcula el área ocupada con una rejilla de 0.5 mm y **se detiene con error** si una pieza se sale de la placa, si choca con otra o si no cabe en la profundidad.

## Acceso a la microSD

La microSD está en el borde corto de la Raspberry Pi, opuesto a los USB. En este acomodo ese borde queda hacia la izquierda, a x = 75 mm. A su izquierda hay una zona libre de 65 × 74 mm, entre la fuente y el router, así que la tarjeta se saca con la puerta abierta sin desmontar nada. Hay que verificarlo con la carcasa real, porque algunas carcasas tapan la ranura.

## Entrada de cables

Todos los cables entran por la **compuerta inferior atornillable** del gabinete, con prensaestopas. La cantidad y el diámetro dependen de las preguntas 6 y 7 de abajo. El plan detallado de pasacables y alivio de tensión es la tarea E1-M6 (fuera de alcance).

## Preguntas abiertas para Eduardo (electrónica)

1. **Modelos comprados:** ¿qué modelo exacto de router Tenda, fuente, adaptadores RS485 y carcasa o disipador de la Raspberry Pi se compraron (#130)? Todo este layout usa modelos de referencia.
2. **Antena 4G:** ¿el router comprado acepta antenas externas? Si no, el gabinete tiene que ser de poliéster (el de este layout). Si sí, ¿se saca la antena por un pasamuros?
3. **Alimentación de entrada:** ¿la estación recibe 120 V CA (fuente CA/CD como la HDR-60-12) o 12 V CD del rancho (batería o solar)? Si son 12 V CD, la fuente se cambia por protección de entrada (fusible, polaridad inversa, TVS) y convertidores, como pide `docs/agent/hardware-boundary.md`.
4. **Router y Raspberry Pi:** el Tenda 4G03 se alimenta con 9 V / 1 A y la Pi con 5 V / 3 A. ¿Van convertidores CD-CD 12→9 V y 12→5 V dentro del gabinete? No están en este layout; caben en el espacio libre, pero hay que asignarles lugar.
5. **UPS y reloj:** `docs/agent/edge-reliability.md` pide una UPS con señal de corte y un RTC (tipo DS3231). ¿Van como HAT sobre la Pi, que cambia la altura, o como módulo aparte en el riel?
6. **Conectores en la compuerta:** ¿cuántos cables salen (entrada de energía, RS485 de la báscula, RS485 del lector, antena) y de qué diámetro? Con eso se eligen los prensaestopas PG.
7. **RS485:** ¿adaptadores USB aislados (como en este layout) o un HAT RS485 sobre la Pi? Con el HAT se liberan unos 12,400 mm² de placa.
8. **Disipación:** ¿cuánta potencia se disipa en total dentro de la caja? El router está especificado para 0 a 40 °C. ¿Basta con sombra y membrana de venteo, o hace falta ventilador? Esto se mide en campo en E2-M3.
9. **Tierra:** ¿la placa y la fuente se conectan a tierra física? ¿Dónde va el borne de tierra?

## Lista de revisión antes de fusionar

- [x] Abrir `layout-v0.step` en SolidWorks y confirmar que importa los 13 sólidos en mm (SOLIDWORKS 2025 SP5.0: 13 sólidos, 0 caras defectuosas, 0 huecos).
- [ ] Medir la placa de montaje real del PST-3040-20P y, si difiere de 286 × 310, corregir `PLACA_W`/`PLACA_H` y regenerar.
- [ ] Respuestas de Eduardo a las preguntas 1 a 4: pueden cambiar piezas del layout.
