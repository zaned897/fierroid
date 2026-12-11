# Gabinetes IP65/66 para la estación (E0-M1)

Relevamiento para elegir el gabinete antes del CAD del layout interno (E0-M3).
Issue: #212 · Owner: Arturo · Revisa: Miguel · Fecha del relevamiento: 2026-12-02.

**Cómo leer las tablas**

- `pendiente` = el dato no está publicado o no se pudo confirmar. No se rellenó con estimaciones.
- Precios en MXN **con IVA**, tal como los publica el proveedor. Se tomaron del índice de búsqueda
  el 2026-12-02. Las fichas de Syscom e Intercompras no se dejaron abrir completas desde la
  herramienta, así que **hay que confirmar precio y existencia en la página antes de comprar**
  (la compra la decide Eduardo; está fuera de alcance).
- Las medidas del gabinete son exteriores (ancho × alto × profundidad). Ningún proveedor publica la
  medida interior libre; donde existe, se da la **placa de montaje** (ancho × alto), que es el área
  útil real para fijar equipo.

## 1. Opciones de gabinete

| # | Modelo | Fabricante | IP | Material | Dimensiones internas (mm) | Precio (MXN) | Proveedor | Enlace | Fecha consulta |
|---|---|---|---|---|---|---|---|---|---|
| A | PST-3040-20A | PRECISION | IP66 / IK10 | Acero, pintura en polvo poliéster; placa galvanizada 1.5 mm | Interior: pendiente. Placa 250 × 365. Exterior 300 × 400 × 200 | 879 | Intercompras (también Syscom) | https://intercompras.com/p/gabinete-precision-pst-20a-acero-x-x-mm-compuerta-inferior-atornillable-204793 | 2026-12-02 |
| B | PST-3040-20P | PRECISION | IP65 | Poliéster; placa de poliéster | Interior: pendiente. Placa 286 × 310. Exterior 300 × 400 × 200 | 1,229 | Intercompras (también Syscom) | https://intercompras.com/p/gabinete-precision-pst-20p-poliester-ip65-uso-en-intemperie-208920 | 2026-12-02 |
| C | NSYPLM43G (Thalassa PLM) | Schneider Electric | IP66 | Poliéster reforzado con fibra de vidrio | Interior: pendiente. Placa: no incluida (se compra aparte). Exterior 430 × 330 × 200 (alto × ancho × prof.) | 2,469 | Cyberpuerta | https://www.cyberpuerta.mx/Computo-Hardware/Servidores/Accesorios-para-Servidores/Racks-y-Gabinetes/Schneider-Electric-Gabinete-de-Montaje-en-Pared-NSYPLM43G-430-x-330mm-Gris.html | 2026-12-02 |
| D | PST-4040-20P | PRECISION | IP65 | Poliéster; placa de poliéster | Interior: pendiente. Placa 307 × 386. Exterior 400 × 400 × 200 | pendiente | Syscom | https://www.syscom.mx/productosinfo/214001 | 2026-12-02 |
| E | Q302018ABI | Hoffman (nVent) | IP66 / NEMA 4X | ABS sin halógenos, 4 mm | Interior: pendiente. Placa ajustable: pendiente. Exterior 300 × 200 × 180 | pendiente | Syscom | https://www.syscom.mx/productosinfo/254539 | 2026-12-02 |

Notas por opción:

- **A**: incluye chapa con llave y compuerta inferior atornillable para glándulas. El fabricante
  sugiere 2 ventilas PST-BC-V60 (abajo entrada, arriba salida) si hay calor; perforarlas baja el IP.
- **B**: mismo cuerpo que A en poliéster. Pesa 2.22 kg (A ≈ 7 kg).
- **C**: es la única IP66 en poliéster/fibra de vidrio que encontré con precio en México. Rango de
  operación −40 a 80 °C según la ficha de Schneider. La placa de montaje es un número de parte aparte
  (pendiente de cotizar).
- **D**: alternativa si la opción B se queda corta (ver §3).
- **E**: queda como referencia de lo que **no** sirve: el área es demasiado chica (ver §3).

## 2. Medidas de componentes

Ninguna pieza de la estación se ha medido todavía en físico. Los modelos exactos del router, la
fuente y los adaptadores RS485 que compró el dueño **no están en el repo** (ver #130), así que se
tomaron como referencia los modelos más probables y se marca la fuente de cada dato. Cuando llegue
el equipo, hay que medir con vernier y reemplazar estas filas.

| Componente | Largo × ancho × alto (mm) | Peso | Fuente |
|---|---|---|---|
| Raspberry Pi 4 (solo placa) | 85.6 × 56.5 × pendiente | pendiente | Datasheet (product brief Raspberry Pi 4 Model B) |
| Raspberry Pi 4 con case o disipador | pendiente | pendiente | Medir (depende del case que se use) |
| Router Tenda 4G (modelo comprado: pendiente) — ref. 4G03 / 4G06 | 185 × 126 × 60 | 280 g (4G03) / 350 g (4G06) | Ficha de catálogo de terceros (e-catalog); confirmar con el modelo real |
| Router Tenda 4G — ref. 4G03 Pro (variante compacta) | 116 × 95 × 26 | 134 g | Datasheet Tenda 4G03 Pro |
| Fuente 12 V — ref. Mean Well LRS-50-12 (50 W) | 99 × 82 × 30 | pendiente | Datasheet vía distribuidor (Master Electronics) |
| Adaptador USB-RS485 aislado — ref. Waveshare USB TO RS232/485/TTL (B), ×2 | 86.5 × 71.6 × 27.4 (c/u) | pendiente | Ficha del distribuidor (RobotShop) |
| Tira de clemas / bornes | pendiente | pendiente | Medir; depende de cuántos circuitos salgan del gabinete |

## 3. ¿Cabe con 30 % libre?

Área ocupada sobre la placa (vista frontal, todo montado plano). Donde falta medida real, uso un
**supuesto de diseño** explícito, no un dato:

| Pieza | Huella usada (mm) | Área (mm²) | Base |
|---|---|---|---|
| RPi 4 + case | 96 × 67 | 6,432 | Placa 85.6 × 56.5 + 5 mm por lado (supuesto) |
| Router Tenda (peor caso) | 185 × 126 | 23,310 | Ref. 4G03/4G06 |
| Fuente 12 V | 99 × 82 | 8,118 | Ref. LRS-50-12 |
| 2 adaptadores RS485 | 2 × (86.5 × 71.6) | 12,387 | Ref. Waveshare (B) |
| Clemas + fusible | 100 × 50 | 5,000 | Reserva (supuesto) |
| **Total** | | **55,247** | |

Para dejar ≥ 30 % libre se necesitan ≥ 55,247 / 0.70 ≈ **78,900 mm²** de placa.

| Opción | Área útil (mm²) | Libre | ¿Cumple ≥ 30 %? |
|---|---|---|---|
| A PST-3040-20A (placa 250 × 365) | 91,250 | 39.5 % | Sí |
| B PST-3040-20P (placa 286 × 310) | 88,660 | 37.7 % | Sí |
| C NSYPLM43G (330 × 430 exterior, placa pendiente) | pendiente | pendiente | Probable, confirmar placa |
| D PST-4040-20P (placa 307 × 386) | 118,502 | 53.4 % | Sí |
| E Q302018ABI (300 × 200 exterior) | < 60,000 | < 8 % | No |

Si el router real es el 4G03 Pro compacto, el total baja a ≈ 43,000 mm² y A/B quedan con ~ 52 % libre.
En profundidad no hay problema: la pieza más alta (router, 60 mm) entra en 200 mm con espacio para
curvas de cable y glándulas.

## 4. Recomendación

**1.ª opción — B: PRECISION PST-3040-20P (poliéster, IP65), $1,229.**

- Deja 37.7 % libre con el router de peor caso (criterio ≥ 30 %).
- El poliéster no se oxida con orines, estiércol ni lavado a presión en la manga, y se calienta
  menos al sol que la lámina de acero. Además pesa 2.22 kg contra ≈ 7 kg del acero: más fácil de
  montar en un poste o en la estructura de la manga.
- Desventaja medible: es IP65, no IP66 (resiste chorros de agua, no chorros fuertes). Si se lava la
  manga con hidrolavadora, el gabinete debe quedar fuera del chorro directo o bajo la sombra/visera.

**2.ª opción — A: PRECISION PST-3040-20A (acero, IP66 / IK10), $879.**

- Más barata ($350 menos), IP66 e IK10 (la clasificación más alta de resistencia a impacto, 20 J).
- 39.5 % libre.
- Desventaja: el acero al sol directo calienta el interior. Con esta opción la **sombra deja de ser
  opcional** y conviene prever las 2 ventilas PST-BC-V60 desde el CAD.

Para ambas: sombra/visera (va en el BOM, #130), glándulas PG para cada cable, y montar la placa de
forma que el router quede arriba (es la pieza que más calor da y la antena LTE sale por arriba).

**No recomendadas**: E (no cabe), C (triplica el costo de A sin ganar área útil comprobada; vale la
pena solo si el dueño exige IP66 en poliéster).

## 5. Pendientes para cerrar

- [ ] Confirmar modelo exacto del router Tenda, la fuente y los adaptadores RS485 (#130) y medirlos.
- [ ] Medir RPi 4 con el case/disipador que se va a usar.
- [ ] Confirmar precios en la página de cada proveedor el día de la compra.
- [ ] Precio de D y E, y número de parte + precio de la placa de montaje para C, si se consideran.
