# Avisos de estaciones (#98)

Cada usuario puede activar correo en **Estaciones → Avisos por correo** para una
organización. Se envía a su correo de acceso; no permite destinatarios arbitrarios.
Por defecto está desactivado. El umbral inicial es 10 minutos, configurable entre
1 y 1440. Se utiliza también al mostrar `Reportando` / `Sin reporte` en la página.
Un último reporte **no confirma conexión actual**. Los pendientes son los de ese
reporte. El correo no diagnostica fallos eléctricos, red ni pérdida de lecturas.

## Operación

1. Aplicar migraciones, incluida `017_station_alerts` con `fierro-api-migrate`.
2. Configurar en el servidor las variables `FIERRO_SMTP_*` de `.env.example`.
   Solo TLS validado: 465 implícito o STARTTLS 587. Credenciales en secretos del
   entorno, nunca variables `VITE_`, repositorio, argumentos ni logs.
3. Ejecutar un proceso independiente de la API y del navegador:

   ```sh
   fierro-station-alerts --watch
   ```

   Alternativa: ejecutar `fierro-station-alerts` cada minuto mediante un
   programador. Necesita `FIERRO_API_DSN` y las mismas variables SMTP que la API.
   Cada ejecución procesa hasta 50 avisos y deja de tomar nuevos a los 45 s;
   cada conexión SMTP tiene timeout de 10 s. `--limit 1..500` ajusta el lote.
   Los fallos devuelven código 1 en modo de una ejecución.

   En Compose, con las variables ya configuradas:

   ```sh
   docker compose --profile alerts up -d --build api station-alerts
   ```

4. El usuario activa sus avisos. Organizaciones demo no envían correo.
   Credenciales SMTP configuradas indican disponibilidad de configuración;
   no prueban que el proveedor o el proceso estén funcionando. Monitorizar el
   proceso y los contadores de envío/fallo. No se inicia ni despliega al instalar.

## Entrega y reintentos

La clave persistida `(user_id, org_id, device_id, last_seen)` representa un
episodio de silencio: solo un envío confirmado para ese último reporte. El
siguiente heartbeat permite un aviso nuevo si vuelve a pasar el umbral. Cambiar
el umbral o desactivar y reactivar no repite un aviso ya confirmado.

Los errores quedan pendientes con reintento (1 minuto inicial, después 5, 10,
15… hasta 60 minutos). Antes de cada intento se vuelven a consultar el reporte,
preferencias, usuario activo y organización de la estación. Recuperadas,
trasladadas, desactivadas o demo dejan de ser elegibles. Un lock asesor de
Postgres evita dos despachadores simultáneos y no bloquea heartbeat/capturas.

SMTP confirma aceptación del proveedor, no llegada a la bandeja. Hay entrega
al menos una vez: una caída después del ACK y antes del commit puede repetir
un correo. Se conserva el mismo `Message-ID`; no se promete entrega exactamente
una vez. No se registran cuerpos, destinatarios, contraseñas ni respuestas SMTP.

API autenticada: `GET/PUT /v1/station-alerts/preferences?org=...`. Usuario normal
queda en su organización (o su demo); superusuario debe elegir `org`. El cuerpo
de escritura solo acepta `enabled` y `silence_minutes`. `/v1/devices` añade
`silence_minutes` y `checked_at` sin cambiar sus equipos visibles.

Validado localmente: 598 pruebas Python con Postgres (SMTP simulado), Ruff,
mypy, contrato, 49 pruebas Node, lint, build y 19 smoke. Capturas de 375 y
1440 px en `docs/design/estaciones/avisos-98-*.png`. Imagen API construida y
comando instalado verificado con `fierro-station-alerts --help`. No se enviaron
correos reales ni se activó el proceso en ningún entorno desplegado.
