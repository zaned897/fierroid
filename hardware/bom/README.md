# BOM de la estación — v1 (borrador)

| | |
|---|---|
| Versión | v1-borrador |
| Fecha | 2026-12-02 |
| Issue | #130 (E1-M9) · Owner: Miguel · Revisa: Arturo |
| Tipo de cambio | No se usó: todos los precios encontrados ya estaban en MXN, con IVA |
| Archivo | [`bom-v1.csv`](bom-v1.csv) |

## Estado: aún no se puede cerrar

**Falta el bloqueador del issue: la lista o los tickets de lo que ya compró el dueño.** Las 4 líneas
`pedido` (Raspberry Pi, báscula con indicador, lector FDX-B y router Tenda 4G) van con modelo,
proveedor y precio en `pendiente`. No se adivinó ningún dato. En cuanto el dueño comparta los tickets
o las ligas, se llenan esas filas y él lo confirma en el PR.

El `TOTAL` actual (**$4,610.79**) es **parcial**: solo suma las líneas `pedido`/`falta` que ya tienen
precio. No incluye el equipo ya comprado ni las 8 líneas `falta` sin precio listadas abajo, así que
**todavía no es el costo real por estación**.

## Cómo se llenó

- Precios tomados el 2026-12-02 de proveedores en México. Las fichas de Syscom e Intercompras no se
  pudieron abrir completas, así que algunos precios salen del índice de búsqueda: **hay que confirmar
  cada precio en la página el día de la compra.**
- `lead_time_dias` va en `pendiente` en todas las líneas: los proveedores no lo publican de forma
  estable (depende de existencias y código postal).
- El gabinete y la placa salen del relevamiento de #212 (`hardware/enclosure/gabinetes.md`, opción
  recomendada PST-3040-20P). La placa viene incluida, por eso va con precio 0.
- Las 6 glándulas PG9 son un supuesto de diseño: alimentación, 2 cables RS485, 2 cables de antena LTE
  y 1 de reserva. Se ajusta con el CAD (E0-M3).

## Revisión técnica, sección 12

El issue pide marcar cada pieza de la sección 12 de `docs/estacion-rpi.md`. **Ese archivo no existe en
`main`** (revisado el 2026-12-02); la lista sale del texto del issue #130.

| Pieza | Decisión | Por qué |
|---|---|---|
| Adaptadores USB-serial aislados | `falta` ×2 | Báscula y lector van por RS485 con tierras distintas en el corral; el aislamiento evita lazos de tierra y puertos quemados (`docs/agent/hardware-boundary.md` §5) |
| Protección de 12 V | `falta` | Fusible, TVS y protección de polaridad inversa en la entrada (`hardware-boundary.md` §5). Falta elegir partes |
| RTC con batería DS3231 | `falta` | La Pi 4 no tiene RTC; sin él, las lecturas tomadas sin red quedan con la hora mal |
| microSD industrial | `falta` | Una microSD de consumo se corrompe con cortes de luz y calor |
| Gabinete | `falta` | Ver #212 |
| Glándulas | `falta` | Cada cable que sale del gabinete necesita su glándula para conservar el IP |
| Antenas 4G | `falta` ×2 | Dentro de un corral metálico la antena interna del router no alcanza (`docs/architecture.md`) |
| Sombra | `falta` | Recomendada en #212: el gabinete queda a sol directo |

Agregada fuera de la sección 12: **fuente 12 V Mean Well RS-50-12** (`falta`). Se usa solo si la
manga tiene corriente de 127 VCA. Si la estación va a batería o solar, esta línea cambia.
**Pregunta abierta para el dueño:** ¿de dónde sale la energía en la manga?

Opcional: 2 ventilas PST-BC-V60. Solo se ponen si el gabinete se calienta, porque bajan el IP. No
entran en el TOTAL.

## Líneas `falta` sin proveedor o sin precio

No cumplen todavía el criterio «cada línea `falta` con proveedor, precio y fecha»:

| Línea | Qué falta |
|---|---|
| Adaptador USB-RS485 aislado | Precio en MXN (la ficha de Newegg México no lo mostró) |
| Protección de entrada 12 V | Elegir partes, proveedor y precio |
| RTC DS3231 | Precio en uelectronics |
| Antena 4G externa | Modelo y precio; antes, confirmar que el router comprado tiene conectores SMA |
| Membrana de venteo | Proveedor en México y precio |
| Soporte de antena RFID | Depende del diseño de #215 |
| Tornillería | Depende del CAD (E0-M3) |
| Sombra / visera | Definir si se compra o se fabrica |

## Foto de lo recibido

Pendiente: se agrega cuando llegue el equipo.

## Verificación

```bash
python3 -c "
import csv;r=list(csv.DictReader(open('hardware/bom/bom-v1.csv')));t=[x for x in r if x['categoria']=='TOTAL'];b=[x for x in r if x['categoria']!='TOTAL']
assert all(x['estado'] in ('pedido','recibido','falta','opcional') for x in b)
assert all(x['proveedor'] and x['fecha_consulta'] for x in b if x['estado']=='falta')
f=lambda v: float(v) if v.replace('.','',1).isdigit() else 0
assert all(abs(f(x['subtotal_mxn'])-f(x['precio_unitario_mxn'])*float(x['cantidad']))<0.01 for x in b if f(x['subtotal_mxn']))
assert abs(sum(f(x['subtotal_mxn']) for x in b if x['estado']!='opcional')-float(t[0]['subtotal_mxn']))<1
print('OK', len(b), 'lineas')"
```

Resultado al 2026-12-02: `OK 18 lineas`. Ojo: la prueba acepta `pendiente` como proveedor, así que
pasar la prueba **no** significa que la tabla de arriba esté resuelta.
