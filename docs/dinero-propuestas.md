# Del Diario a una propuesta de dinero (#176)

Una nota puede producir cero o varias propuestas. Se revisan, editan y confirman
explicitamente: no aparecen en el ledger ni en las cuentas del hato hasta entonces.
La captura manual de la etapa 1 sigue disponible. La interfaz de revision es #177.

## Estado de entrega

Implementacion local de API, cola y evaluador. La opcion viene **apagada**.
La [evaluacion local con dobles](dinero-propuestas-evaluacion-local.md) cubre las
25 notas del fixture, pero no demuestra el criterio de calidad del modelo real.
Antes de activar o cerrar #176 hay que ejecutar `--real`, revisar su tabla y
obtener al menos 80% de notas con tipo, monto y categoria correctos.

La referencia `docs/finanzas/modelo-dinero.md` del issue no existe en esta base.
Se reutilizan los contratos y reglas documentados en [Dinero etapa 1](dinero-api.md).

## Flujo y persistencia

1. `POST /v1/journal` y `POST /v1/animals/{tag}/journal` guardan la nota y, con la
   opcion activada, un trabajo en la **misma transaccion**. Las categorias
   alimentacion, insumos y manejo, menciones de dinero o numeros activan el filtro.
   Este filtro permite candidatos; es el extractor quien devuelve cero o mas propuestas.
2. El worker separado lee notas de la cola; el proceso HTTP nunca llama al modelo.
   Una caida del proveedor no retrasa ni revierte el guardado de la nota.
3. La salida estructurada se valida con Pydantic. El importe se normaliza a Decimal
   desde evidencia literal del texto. Una cifra junto a kg no se convierte en costo.
   `3 mil`, `$3,000` y `tres mil pesos` equivalen a 3000 MXN. Los importes ambiguos
   quedan nulos y se pregunta. El modelo no puede establecer organizacion, autor,
   estado ni fuente. Solo recibe aretes asociados a esa nota, nunca otro rancho.
4. `money_proposals` guarda el borrador original y su nota de origen, supuestos,
   campos pendientes, hasta una pregunta, modelo/version y resolucion.
   Los datos incompletos viven fuera de `money_movements`, cuyos importes y
   destinos deben ser completos. Una venta sin peso puede proponerse y confirmarse
   sin inventar un peso.
5. Confirmar combina borrador y ediciones, valida `MovementIn` y las reglas del
   ledger existente. Movimiento y resolucion se confirman en una sola transaccion.
   `confirmed_movement` contiene los valores finales, mientras `data` conserva la
   sugerencia original. Se conserva el `source_entry_id` de la nota autenticada.

La migracion es `018_money_proposals.sql`; 017 esta reservada para avisos de estaciones.

## Cola y fallos

- Persistente en Postgres, sin Redis ni dependencia de memoria del servidor web.
- Exclusividad mediante `FOR UPDATE SKIP LOCKED`; concesion de 90 segundos con
  token distinto en cada intento. Un proceso antiguo no publica sobre un trabajo recuperado.
- Timeout del proveedor de 15 segundos; sin reintentos ocultos del SDK. Maximo
  tres intentos por nota, con esperas de 30 y 60 segundos mas jitter de 0 a 10 segundos.
  El tercero fallido o
  interrumpido pasa a `failed`. El log guarda UUID, clase del error e intento;
  nunca el texto de la nota, la respuesta o la clave.
- El proceso puede reiniciarse sin perder trabajos; los UUID de propuestas y del
  movimiento confirmado son deterministas para evitar duplicados.
- `--limit` limita cada tanda; `--watch` revisa cada cinco segundos. Sin worker,
  las notas quedan guardadas y la cola espera. No hay promesa de propuestas inmediatas.
- Una falla de la base de datos se informa como tal; no se devuelve exito si no
  pudo persistirse la nota. Un fallo del modelo queda aislado de ese guardado.

## API

Todas las rutas requieren autenticacion y Postgres. El usuario normal solo ve su
organizacion (o su demo autorizada); el superusuario debe indicar `?org=<slug>`.

| Peticion | Resultado |
|---|---|
| `GET /v1/dinero/propuestas?org=...` | Pendientes con nota original, supuestos y pregunta |
| `GET /v1/dinero/propuestas?estado=todos&limit=20&cursor=...` | Historial paginado; tambien admite confirmado/descartado |
| `POST /v1/dinero/propuestas/{uuid}/confirmar` con `{}` | Confirma los valores completos de la propuesta |
| Mismo POST con `{"amount_mxn":"3250.50"}` | Confirma con ediciones; tambien acepta fecha, tipo, categoria, alcance, animales, corral y periodo |
| `POST /v1/dinero/propuestas/{uuid}/descartar` | Descarta sin agregar dinero |

Un campo pendiente debe resolverse antes de confirmar, incluido un periodo
ambiguo como "me dura un mes". Importes se envian como texto decimal.
Un reintento de confirmacion con las mismas ediciones devuelve el mismo
movimiento; otras ediciones dan 409. Repetir descarte es idempotente. No se
confirma una propuesta descartada ni se descarta una confirmada. IDs ajenos dan
404. Ediciones invalidas dan 422; el borrador permanece pendiente. Las ediciones
no admiten `source_entry_id`, organizacion, autor, UUID ni estado.

## Ejecutar y evaluar

Con el entorno Python del repositorio instalado:

```bash
# Local: sin red ni clave; comprueba procesamiento, NO calidad del modelo.
python scripts/evaluar_notas_dinero.py --output /tmp/notas-local.md

# Solo despues de configurar ANTHROPIC_API_KEY localmente. 25 llamadas externas.
python scripts/evaluar_notas_dinero.py --real --output /tmp/notas-real.md
```

El evaluador real no entrega las respuestas esperadas al modelo. Compara el
numero de movimientos, tipo, importe exacto y categoria de cada nota, sin
importar el orden de movimientos. Guarda tabla Markdown y detalle JSON.
Errores del proveedor cuentan como fallo; no se omiten del denominador.
El criterio automatizado de calidad es 20 de las 25 notas; revisar tambien
preguntas, destinatarios, periodos y notas sin dinero en el detalle JSON.
No se ejecuta `--real` en CI.

Si no alcanza 80%, el plan B del issue es evaluar solo gastos:
`python scripts/evaluar_notas_dinero.py --real --solo-gastos --output /tmp/notas-gastos.md`.
Este comando mide el fallback; **no cambia el worker**. Si se elige ese alcance,
debe restringirse la implementacion a gastos y repetir las pruebas antes de activarla.
Si tampoco alcanza el umbral, mantener la opcion apagada y pausar etapa 2.

Despues de aprobar la evaluacion, configurar en el `.env` local (nunca versionarlo):

```dotenv
FIERRO_DINERO_PROPUESTAS_ENABLED=1
ANTHROPIC_API_KEY=<clave local>
```

```bash
docker compose --profile money up -d --build db api money-proposals
```

Fuera de Compose, configurar `FIERRO_API_DSN`, aplicar migraciones y ejecutar
`fierro-money-proposals --watch`. Usa el mismo modelo del asistente; el evaluador
admite `--model` para medir explicitamente otra configuracion. La version del
prompt queda registrada junto con la version del modelo devuelta por el proveedor.
La fecha de referencia es el dia UTC de `occurred_at` de la nota: reintentar al
dia siguiente no desplaza expresiones como "hoy" o "ayer".

Para detener nuevas extracciones, poner la opcion a 0, recrear el servicio API y
detener el worker. Las propuestas existentes siguen disponibles para revision.
No se borran notas, movimientos ni trabajos pendientes.

## Verificacion local

```bash
ruff check apps scripts
mypy apps/api/src apps/device-agent/src scripts
FIERRO_TEST_PG_DSN=postgresql://... pytest apps/device-agent apps/api tools/agentes -q
python -m fierro_api.contract --check
```

Las pruebas usan dobles deterministas del proveedor y Postgres real para
transacciones, aislamiento, concurrencia, recuperacion de trabajos e idempotencia.
El contrato OpenAPI queda versionado con las tres rutas nuevas.
