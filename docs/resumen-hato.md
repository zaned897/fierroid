# Resumen del hato (#79)

`GET /v1/hato/resumen?org=...&desde=...&hasta=...&incluir_pruebas=false`
requiere sesión. El usuario normal queda en su organización o su demo permitido;
un superusuario debe indicar `org`. Las fechas opcionales son ISO con zona
horaria, inclusivas y por fecha de captura. Un rango invertido devuelve 422.
Sin fechas se consulta todo el historial hasta el corte del servidor.

La consulta lee **todas** las capturas del alcance, sin `limit` ni cursor. Incluye
solo filas capturadas y recibidas antes del corte. Una lectura sincronizada
tarde entra con su fecha original en la siguiente consulta. La pertenencia de
las capturas sigue la relación existente estación → rancho → organización;
esto no afirma la propiedad actual de los animales.

- **Animales con lecturas:** aretes distintos con al menos una captura en el
  periodo después de filtrar fuentes. También cuentan si su peso es nulo o
  inestable: haber capturado no significa tener un peso válido.
- **Última captura:** máxima fecha de captura, con `event_id` como desempate;
  no usa fecha de sincronización. Sin capturas es `null`.
- **Variación:** último menos penúltimo peso estable, finito, no negativo y
  fechado, del mismo animal y periodo. Sin dos pesos válidos es `null`, aun
  cuando existan otras capturas. Incluye los dos eventos fuente y sus fechas.
  No es kg/día ni aplica el descarte de atípicos del total del asistente.
- **Pruebas:** excluye `mock`, `synthetic`, `proto-*` por defecto mediante
  `hato.es_prueba`. La opción explícita las incorpora al recuento, última
  captura y variación. La página lo anuncia de forma visible.

Se reutiliza `puntos_tendencia` sin cambiar su comportamiento por defecto ni las
reglas de atípicos, tendencia y suma existentes. Este resumen no presenta un
peso total ni métricas económicas. La respuesta incluye `org`, `desde`, `hasta`,
`corte`, `incluye_pruebas` y `regla` para poder explicar cada cifra.

En Pesajes, el bloque usa `usePanelResource`, permite consultar fechas locales
del dispositivo y abre la ficha por la pareja **organización + arete**. Cambiar
de organización o filtros descarta la vista anterior. Un fallo de refresco
anuncia que sigue mostrando la última consulta; un 403 limpia sus datos.

La implementación carga el historial del alcance en memoria (sin truncarlo).
Si el volumen lo exige, optimizar la consulta conservando estas mismas
definiciones y las pruebas de independencia de paginación.

Validado localmente: 595 pruebas Python con Postgres, Ruff, mypy, contrato,
49 pruebas Node, lint, build y 18 smoke de navegador. Las capturas de 375 y
1440 px están en `docs/design/hato/resumen-79-*.png`; se oculta solo la barra
fija global para capturar el bloque completo. No hay desbordamiento horizontal.
