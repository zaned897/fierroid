# Aparte en la manga: indicar el corral según el peso (spike #97)

Estado: spike. Hay un documento y una prueba de concepto con datos simulados.
No se compra hardware. **Qué indicador se compra lo decide el dueño.**
Épica #93 · Diseño: propuesta F.

## Qué resuelve

Hoy la estación guarda el pesaje estable en la outbox (`capture_once()` → `store.save_reading()`).
Si en ese mismo momento la manga muestra **a qué corral va el animal**, el lote se separa por tamaño
en una sola pasada, sin celular y sin esperar a la nube.

Reglas que no se negocian:

1. El indicador se activa **después** del commit en la outbox. Si falla, se registra en el log y la
   lectura ya está a salvo (invariante raíz).
2. Sin rangos configurados no se muestra corral. Si un peso no cae en ningún rango, se indica
   «sin corral»; nunca se elige el corral más cercano.
3. Nada de puertas automáticas: un error con el animal adentro es un tema de seguridad (fuera de
   alcance).

## 1. Opciones de indicador

Criterios: se tiene que leer a pleno sol a 3–5 m, aguantar polvo y lavado, funcionar con los 12 V de
la estación y ser fácil de entender para el peón.

| Opción | Legibilidad al sol | Polvo / agua | Energía | Costo aproximado | Fuente |
|---|---|---|---|---|---|
| **Torreta de luces por color** (3–4 colores, un color por corral) | Muy buena: está hecha para señalización industrial, se ve de lejos | IP65 de fábrica | 12–24 VCD, directo de la línea de 12 V | Pendiente de cotizar (Syscom no publica el precio sin cuenta) | QLIGHT MFL125, Syscom; Banner TL50 |
| **Display de 7 segmentos grande** (4.7″, número o letra de corral) | Buena con LED rojo de alto brillo; hay que comprobarlo en el campo | No viene sellado: necesita su propia caja con ventana | 5 V con driver (MAX7219 o similar) | Pendiente; se vende en uelectronics | uelectronics |
| **Matriz LED P10 exterior** (32 × 16; letra del corral + peso) | Muy buena: ≥ 5,500 cd/m² en módulos de exterior | El módulo es de exterior, pero el controlador necesita caja | 5 V; consumo alto con todo encendido (pendiente medir) | US$2.40–3.00 por módulo FOB, mínimo 10 piezas; se necesita controlador aparte | made-in-china (Niluo) |
| **Pantalla HDMI de 7″ «legible al sol»** (1,000 nits) | Regular: 1,000 nits apenas compite con el sol directo; una pantalla común (~400 nits) no se lee | Nada sellado: requiere caja con ventana y se raya | 5 V | US$98.05 (Newhaven, 7″ IPS 1000 nits) | Newhaven Display |

### Recomendación (la decisión es del dueño)

**Torreta de luces de 3 colores, un color por corral.**

- Es la única opción que ya viene con **IP65 y 12 V**: no necesita otra caja ni otra fuente.
- Para el peón, «luz verde = corral A» se entiende sin leer nada, aunque esté lejos o haya polvo.
- La Pi la maneja con relés o transistores, una salida por color. El driver es sencillo y se puede
  probar sin hardware.

Límites que el dueño debe aceptar:

- **Máximo 3–4 corrales** (uno por color). Si hacen falta más, la opción es la matriz P10.
- **Daltonismo**: cada color está en una posición fija de la torre (abajo, en medio, arriba). Hay
  que enseñar «la luz de abajo es A», no solo «la verde es A».
- No muestra el peso. Si se quiere ver el peso en la manga, la siguiente opción es el display de
  7 segmentos.

## 2. Cómo llegan los rangos a la estación sin señal

```
Celular (PWA)                   API                        Estación (RPi)
  define corrales del lote  →   guarda config + versión  →  al haber señal la baja y la
  (nombre, min_kg, max_kg)      por estación                escribe en disco (JSON)
                                                            sin señal: usa el último JSON
```

1. **En el celular** el ganadero define los corrales del lote: nombre, kilos mínimos y máximos.
   La PWA no deja guardar rangos que se traslapen. Esa pantalla queda fuera de este spike.
2. **La API** guarda esa configuración por estación, con `version` y fecha. Agregarla es un cambio
   de contrato y va en un ticket aparte.
3. **La estación** baja la configuración cuando tiene señal (por ejemplo, en la respuesta del
   heartbeat) y la escribe de forma atómica: archivo temporal, `fsync` y `rename`, como pide
   `edge-reliability.md` §3. Un corte de luz a la mitad nunca deja un JSON a medias.
4. **Sin señal** se usa el último archivo guardado. La prueba de concepto lo lee de
   `FIERRO_APARTE_RANGOS` al arrancar.
5. **Si nunca llegó una configuración**, no hay archivo y no se indica nada: la estación pesa igual
   que hoy. Si el archivo está dañado, se registra como error y tampoco se indica nada. No se adivina.

Formato del archivo (el que lee la prueba de concepto):

```json
{"version": 3, "corrales": [
  {"nombre": "A", "min_kg": 0,   "max_kg": 250},
  {"nombre": "B", "min_kg": 250, "max_kg": 350}
]}
```

`min_kg` entra en el rango y `max_kg` no: un animal de 250.0 kg va al corral B.

## 3. Prueba de concepto (incluida en este PR)

- `apps/device-agent/src/fierro_device/aparte.py`: las funciones puras `corral_para()` y
  `validar_rangos()`, `cargar_rangos()` para leer el JSON, el indicador simulado `IndicadorLog`
  (escribe `APARTE tag=… peso=… -> CORRAL B` en el log) e `indicar()`, que nunca lanza una excepción.
- `main.py`: `capture_once()` llama a `indicar()` **después** de `save_reading()` y solo si la
  lectura se insertó.
- `apps/device-agent/tests/test_aparte.py`: bordes de los rangos, sin rangos, peso fuera de todo
  rango, traslapes, archivo dañado, un indicador que falla y no impide guardar, y que el indicador
  se ejecuta con la lectura ya guardada.

Cómo probarlo sin hardware:

```bash
echo '{"version":1,"corrales":[{"nombre":"A","min_kg":0,"max_kg":400},{"nombre":"B","min_kg":400,"max_kg":900}]}' > /tmp/corrales.json
FIERRO_MOCK_HW=1 FIERRO_APARTE_RANGOS=/tmp/corrales.json fierro-device
# en el log: APARTE tag=982000... peso=... -> CORRAL A
```

## 4. Riesgos

| Riesgo | Mitigación |
|---|---|
| Configuración vieja: los rangos son del lote de ayer | El JSON trae `version` y fecha. El siguiente slice muestra la versión al arrancar y la manda en el heartbeat |
| Dos animales en la ventana de captura | La estación ya anula la ventana con dos aretes (#181). Sin lectura no hay indicación |
| El peón no ve o no entiende la señal | Torreta a la altura de los ojos, del lado del peón; se prueba en el campo antes de darlo por bueno |
| El indicador consume de más o mete ruido en los 12 V | Se mide en el banco antes del campo; fusible propio para el indicador |
| Animal en el corral equivocado | El indicador solo sugiere. El aparte lo hace una persona y no hay puertas automáticas |

## 5. Siguiente slice (tickets aparte)

1. **API**: configuración de corrales por estación, con versión. Es un cambio de contrato.
2. **Estación**: bajar la configuración con el heartbeat, escritura atómica y recarga sin reiniciar.
3. **Driver real** del indicador que elija el dueño, con prueba en el banco (HIL).
4. **PWA**: pantalla para definir los corrales del lote.
5. **Prueba en el campo** con un lote real: legibilidad y aciertos del aparte.

## Fuentes

- Torreta QLIGHT MFL125 (12–24 VCD, IP65): https://www.syscom.mx/productosinfo/245176
- Torreta Banner TL50 (12–30 VCD, IP65): https://www.bannerengineering.com/mx/es/products/part.812994.html
- Display de 7 segmentos de 4.7″: https://uelectronics.com/producto/display-7-segmentos-4-7-pulgadas-rojo/
- Módulo P10 exterior: https://es.made-in-china.com/video-channel/niluoled_dAHRIyVxaYht_LED-Module-LED-Display-Single-White-Module.html
- Pantalla de 7″ y 1000 nits: https://newhavendisplay.com/es/7-0-pulgadas-ips-hdmi-tft-módulo-sin-pantalla-táctil

Consultado el 2026-12-02. Precios aproximados, para comparar; se cotizan otra vez antes de comprar.
