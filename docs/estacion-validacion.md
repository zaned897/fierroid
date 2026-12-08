# Validación en banco de la electrónica de la estación

> Issue #232 · Refs #185 · Responsable: Arturo · Entrega: mié 16 dic 2026
>
> **Estado:** protocolo listo; **mediciones pendientes**. Las hojas de registro están vacías a
> propósito: cada valor se llena con el equipo real en la mesa, con fecha, equipo (marca y modelo)
> y foto o captura. **Nunca se escribe un valor estimado o inventado** (regla 1 de `CLAUDE.md`).
> Una celda sin medir dice `pendiente`.

## 0. Para qué sirve

Antes de escribir los drivers (#186, #187) y de armar la estación completa (#188) hay que saber que la
electrónica que ya llegó es confiable: que la alimentación aguanta con todo encendido, que el bus RS485
entrega tramas limpias y que el lector FDX-B lee a la distancia que necesita la manga. La báscula
**todavía no se compra**: su sección queda como protocolo y hoja vacía (§5).

Cada prueba tiene **pasos**, **hoja de registro** y **criterio de pasa / no pasa**. Los criterios
marcados *(propuesto)* son un punto de partida; si la hoja de datos del equipo da otro valor, manda la
hoja de datos y se anota cuál se usó.

## 1. Equipo bajo prueba

Llenar antes de medir. Sin marca y modelo no cuenta ninguna medición.

| Equipo | Marca | Modelo | N.º de serie / firmware | Origen del dato (etiqueta, manual) | Foto | Estado |
|---|---|---|---|---|---|---|
| Raspberry Pi 4 (RAM) | Raspberry Pi Ltd | pendiente | pendiente | pendiente | pendiente | pendiente |
| microSD | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Fuente 12 V | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Convertidor 12 V → 5 V (o fuente USB-C de la RPi) | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Adaptador USB-RS485 n.º 1 (lector) | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Adaptador USB-RS485 n.º 2 (indicador) | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Lector fijo FDX-B | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Antena del lector | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| Router Tenda 4G | Tenda | pendiente | pendiente | pendiente | pendiente | pendiente |
| Báscula + indicador | — | — | — | — | — | **sin comprar** (§5) |

`Estado`: `en mesa`, `pedido` o `falta`. Lo que no esté `en mesa` va a §7.

## 2. Material e instrumentos

- Multímetro digital (anotar marca y modelo; idealmente con True RMS y resolución de 10 mV).
- Cables Dupont / puntas de prueba, cinta de aislar, flexómetro o cinta métrica en cm.
- PC o la RPi del banco con Python 3 y `pyserial` (`pip install pyserial`).
- Resistencias de 120 Ω (terminación) y, si el adaptador no trae bias, 2 de 680 Ω.
- Aretes FDX-B (mínimo 2, con su número impreso de 15 dígitos anotado).
- Para la báscula (cuando llegue): masas conocidas, ver §5.
- Teléfono para fotos. Las fotos van en `docs/estacion-validacion/fotos/` con el nombre
  `AAAAMMDD-prueba-detalle.jpg` (cada foto de 1 MB o menos).

## 3. Alimentación

**Objetivo:** que la fuente de 12 V y los 5 V de la RPi estén dentro de tolerancia en reposo y con
todo encendido, y que la RPi no reporte bajo voltaje.

### Pasos

1. Fuente de 12 V **sin carga**: medir el voltaje en sus bornes de salida.
2. Conectar todo lo que va a la fuente (RPi por su convertidor, router, lector) pero dejar la RPi
   apagada si se puede: medir 12 V en la entrada del equipo más lejano.
3. Encender la RPi y esperar a que arranque (reposo). Medir:
   - 12 V en la bornera de entrada.
   - 5 V en la RPi entre el pin 2 (5 V) y el pin 6 (GND) del GPIO.
   - En la RPi: `vcgencmd get_throttled` y `vcgencmd measure_volts core`.
4. **Carga completa:** router con datos activos, lector leyendo de forma continua y la RPi con la CPU
   al 100 % durante 5 minutos (`stress-ng --cpu 4 --timeout 300` o
   `for i in 1 2 3 4; do (yes > /dev/null &); done`, y después `killall yes`). Repetir las medidas
   del paso 3 al final de los 5 minutos.
5. Revisar `dmesg | grep -i voltage` después de la prueba.

### Criterio

| Medida | Pasa *(propuesto)* |
|---|---|
| 12 V sin carga y con carga | 11.4 V a 12.6 V (±5 %), o la tolerancia de la hoja de datos de la fuente |
| 5 V de la RPi, reposo y carga | 4.75 V a 5.25 V |
| `vcgencmd get_throttled` | `throttled=0x0` al final de la carga completa |
| `dmesg` | sin `Undervoltage detected` |

### Hoja de registro

| Fecha | Condición | 12 V (V) | 5 V RPi (V) | `get_throttled` | `measure_volts core` | Multímetro | Foto / captura | Pasa |
|---|---|---|---|---|---|---|---|---|
| pendiente | Sin carga | pendiente | — | — | — | pendiente | pendiente | pendiente |
| pendiente | Reposo | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Carga completa 5 min | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |

## 4. Bus RS485

**Objetivo:** que cada equipo (lector e indicador) llegue por **su propio** adaptador con A/B bien
puestos, terminación y bias correctos, y que `captura_serial.py` reciba tramas.

### 4.1 Cableado, terminación y bias (equipo apagado)

1. Anotar qué cable es A (D+, a veces marcado `485+`) y cuál es B (D−, `485−`) en el equipo y en el
   adaptador. **Ojo:** algunos fabricantes invierten la nomenclatura; si no llega nada, se prueba
   cruzando A/B (§4.2, paso 4).
2. Con todo **apagado**, medir la resistencia entre A y B en el extremo del adaptador:
   - ~120 Ω: hay una sola terminación.
   - ~60 Ω: hay terminación en los dos extremos (lo correcto para cables largos).
   - Muy alta (kΩ): no hay terminación. Con cables de 1–3 m en el banco suele funcionar igual; se
     anota.
3. Revisar si el adaptador trae bias (pull-up en A y pull-down en B; en algunos se activa con un
   jumper o DIP). Anotar.
4. Encender el adaptador y el equipo, **sin tráfico**: medir el voltaje entre A y B (A respecto a B).
5. Si el adaptador es aislado, anotar si la tierra del bus (GND/ISO-GND) va conectada al equipo.

**Criterio *(propuesto)*:** sin tráfico, V(A−B) ≥ +200 mV (bus en reposo definido por el bias). Si es
menor o negativo, el bias falta o A/B están cruzados: se anota y se corrige antes de §4.2.

### 4.2 Tramas con `captura_serial.py`

1. Conectar el adaptador a la PC o la RPi y anotar el puerto. En Linux, la ruta estable:
   `ls -l /dev/serial/by-id/`. En Windows, el `COMx` del Administrador de dispositivos.
2. Configuración serie del manual o del menú del equipo (baudios, paridad, bits de datos y de paro,
   dirección si usa Modbus). Si el equipo necesita un comando para emitir, anotar el comando exacto.
3. Capturar 30 s del **lector** con un arete apoyado en la antena:

   ```bash
   python hardware/test-fixtures/captura_serial.py /dev/ttyUSB0 --baudios 9600 --segundos 30 \
       --nota "lector <modelo>, arete <15 digitos> quieto sobre la antena" \
       --salida hardware/test-fixtures/lector-fdxb-<modelo>
   ```

4. Si no llega nada: probar los baudios del manual, luego 9600, 19200, 38400, 57600 y 115200; después
   cruzar A/B. Anotar cada intento en la hoja (aunque salga vacío).
5. Repetir con el **indicador** cuando llegue la báscula (§5), con
   `--salida hardware/test-fixtures/indicador-<modelo>`.
6. Las capturas válidas se quedan como fixtures, con el formato y la lista mínima de #185.
   **Ninguna captura se edita a mano**; si salió mal, se repite.

**Criterio:** pasa si la captura del lector tiene bytes y en el `.txt` se reconoce el número del arete
(o un patrón que se repite cada vez que se acerca el mismo arete), con 0 errores de comunicación
evidentes (bytes basura entre tramas) en 30 s.

### Hoja de registro

| Fecha | Equipo | Adaptador (modelo, aislado sí/no) | Puerto | R(A−B) apagado (Ω) | Bias (sí/no, cómo) | V(A−B) reposo (V) | Baudios / formato | Archivo de captura | Pasa |
|---|---|---|---|---|---|---|---|---|---|
| pendiente | Lector FDX-B | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Indicador | — | — | — | — | — | — | — | sin báscula |

## 5. Báscula e indicador (protocolo; compra pendiente)

> **La báscula no se ha comprado.** Esta sección queda como protocolo con la hoja vacía. Lo que hace
> falta comprar se anota en el PR de #232 (de la línea `pesaje` del BOM, #130 / PR #224): báscula
> ganadera con indicador y display propio con **salida RS485** y modo de salida continua en kg.

### Preparación

- Báscula nivelada sobre piso firme, encendida 15 min antes (calentamiento de la celda).
- Indicador en **kg**, en **salida continua**; anotar capacidad máxima y división (resolución, *d*).
- Masas conocidas: pesas certificadas o costales pesados antes en una báscula de referencia
  (anotar cuál y su división). Mínimo **3 masas** que cubran el rango de uso, por ejemplo una
  ~50 kg, una ~150 kg y una ~300 kg o más (combinando costales y personas pesadas en la báscula de
  referencia si no hay pesas grandes).
- Durante todas las pruebas, `captura_serial.py` corre en paralelo para guardar la trama del
  indicador (sirve también para #185 y #186).

### 5.1 Cero

1. Plataforma vacía; poner en cero con el botón del indicador.
2. Leer el display a los 0, 1 y 5 minutos sin tocar nada.

**Criterio *(propuesto)*:** el cero no se mueve más de ±1 *d* en 5 minutos.

### 5.2 Linealidad

1. Desde cero, subir cada masa conocida, de menor a mayor, y anotar la lectura estable.
2. Bajar en orden inverso y anotar de nuevo (detecta histéresis).

**Criterio *(propuesto)*:** error (lectura − masa conocida) ≤ ±0.5 kg en cada punto, o lo que dé la
hoja de datos del indicador si es más estricto.

### 5.3 Repetibilidad

1. Con la misma masa (la intermedia), subir y bajar **10 veces**; anotar cada lectura estable.
2. Calcular el rango (máx − mín) y la desviación estándar.

**Criterio *(propuesto)*:** rango ≤ 0.5 kg. Coincide con la banda de estabilidad que usa la estación
(`DEFAULT_ESTABLE_BANDA_KG = 0.5` en `apps/device-agent/src/fierro_device/settings.py`).

### 5.4 Tiempo hasta peso estable y regreso a cero

1. Con cronómetro (o leyendo los tiempos del `.txt` de la captura), medir desde que la masa queda
   sobre la plataforma hasta que el indicador marca **estable**.
2. Quitar la masa y medir el tiempo hasta que regresa a cero estable.

**Criterio *(propuesto)*:** estable en ≤ 3 s con masa quieta; regreso a ±1 *d* de cero en ≤ 3 s. La
estación descarta un pesaje si no hay regreso por debajo de `DEFAULT_CERO_KG = 20` kg, así que un
regreso lento se traduce en pesajes perdidos.

### Hoja de registro de la báscula

Equipo: báscula `pendiente`, indicador `pendiente`, capacidad `pendiente`, división *d* `pendiente`,
referencia de masas `pendiente`.

| Fecha | Prueba | Masa conocida (kg) | Lectura (kg) | Error (kg) | Tiempo a estable (s) | Captura | Pasa |
|---|---|---|---|---|---|---|---|
| pendiente | Cero 0 / 1 / 5 min | 0 | pendiente | pendiente | — | pendiente | pendiente |
| pendiente | Linealidad ↑ masa 1 | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Linealidad ↑ masa 2 | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Linealidad ↑ masa 3 | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Linealidad ↓ masa 2 | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Linealidad ↓ masa 1 | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | Regreso a cero | 0 | pendiente | pendiente | pendiente | pendiente | pendiente |

Repetibilidad (masa intermedia = `pendiente` kg):

| # | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Rango | Desv. est. | Pasa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lectura (kg) | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente | pendiente |

## 6. Lector FDX-B

**Objetivo:** distancia máxima de lectura con la antena a 3 alturas y confiabilidad con lecturas
repetidas del mismo arete.

### Preparación

- Antena fija en un soporte **no metálico** (madera o plástico) para la primera ronda. Si hay tiempo,
  repetir con la antena junto a una lámina o tubo metálico, porque en la manga así va a quedar.
- Alturas del centro de la antena al piso: 3 alturas dentro del rango del soporte de #215
  (900 a 1,500 mm), por ejemplo **900, 1,200 y 1,500 mm**.
- Alejar celulares, cables de corriente y fuentes conmutadas al menos 1 m de la antena.
- `captura_serial.py` corriendo durante todas las pruebas.

### 6.1 Distancia máxima

1. Sostener el arete con la cara paralela a la antena, a la altura del centro.
2. Acercarlo despacio desde 1 m hasta que el lector reporte el arete; anotar la distancia.
3. Repetir 3 veces por altura y con el arete girado 90° (orientación desfavorable).

**Criterio *(propuesto)*:** distancia con arete paralelo ≥ la de la hoja de datos menos 20 %. Si la
hoja no da distancia, el mínimo útil es 30 cm (ancho típico de paso entre la antena y la oreja;
confirmar con el relevamiento de la manga, #213).

### 6.2 Lecturas repetidas

1. A la mitad de la distancia máxima medida, pasar el mismo arete **20 veces** frente a la antena a
   velocidad de paso de un animal (~1 m/s).
2. Contar cuántas pasadas dieron el número correcto (comparar con los 15 dígitos impresos).
3. Repetir con un segundo arete.

**Criterio *(propuesto)*:** 20 de 20 pasadas leídas, sin ningún número distinto al impreso.

### Hoja de registro del lector

Equipo: lector `pendiente`, antena `pendiente`, aretes usados: A `pendiente` (15 dígitos), B
`pendiente`.

| Fecha | Altura (mm) | Montaje (madera / metal) | Orientación | Distancia 1 (cm) | Distancia 2 (cm) | Distancia 3 (cm) | Captura | Pasa |
|---|---|---|---|---|---|---|---|---|
| pendiente | 900 | pendiente | paralelo | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | 900 | pendiente | 90° | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | 1,200 | pendiente | paralelo | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | 1,200 | pendiente | 90° | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | 1,500 | pendiente | paralelo | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | 1,500 | pendiente | 90° | pendiente | pendiente | pendiente | pendiente | pendiente |

| Fecha | Arete | Distancia de prueba (cm) | Leídas / 20 | Números distintos al impreso | Captura | Pasa |
|---|---|---|---|---|---|---|
| pendiente | A | pendiente | pendiente | pendiente | pendiente | pendiente |
| pendiente | B | pendiente | pendiente | pendiente | pendiente | pendiente |

## 7. Qué falta

Se actualiza al hacer las mediciones.

| Pieza | Estado | Bloquea | Nota |
|---|---|---|---|
| Báscula con indicador RS485 | **sin comprar** | §5 completo, capturas del indicador (#185), driver #186 | Línea `pesaje` del BOM (#130); la compra la decide el dueño |
| Masas conocidas para §5 | pendiente | §5 | Pesas o costales pesados en una báscula de referencia |
| Resto del material de §1 | pendiente | según la pieza | Llenar con lo que de verdad está en la mesa |

## 8. Resumen de resultados

| Prueba | Fecha | Resultado | Nota |
|---|---|---|---|
| Alimentación (§3) | pendiente | pendiente | |
| RS485 lector (§4) | pendiente | pendiente | |
| RS485 indicador (§4) | — | sin báscula | |
| Báscula (§5) | — | sin báscula | |
| Lector FDX-B (§6) | pendiente | pendiente | |
