# #177 · Unidad 0: Inversión y propuestas «Por confirmar»

Estado: maqueta interactiva aprobada por el dueno, incluidos el nombre
**Inversión** y la eliminacion de conceptos mediante anulacion.
Rama: `agente/dinero-e2-bandeja`, desde `main`.
Esta entrega contiene solo la maqueta y su evidencia; funciona sin backend.
La integracion real depende de #176, que sigue pendiente de evaluacion con
modelo real y merge.

## Resultado revisable

1. Bandeja y contador con nota original citada, fecha asumida resaltada y una
   pregunta cuando falta monto o periodo. Las tarjetas usan `article` y container queries.
2. Confirmar, editar y descartar datos de ejemplo. El dialogo usa formularios
   nativos; la confirmacion incompleta requiere aclarar los datos antes de continuar.
3. Aviso del Diario y estados sin pendientes, deteccion apagada o fallida: sin
   contador ni bandeja vacia. Los movimientos confirmados se muestran solo en el
   resumen de ejemplo. Descartar conserva la nota.

Ajustes solicitados en la revision: el titulo, menu y resumen se llaman
**Inversión**. Los conceptos confirmados tienen **Eliminar**, con confirmacion:
la accion anula el movimiento, lo retira del total y conserva el original en
«Ver conceptos anulados». Cancelar conserva tanto el concepto como el total.
Las propuestas pendientes siguen usando «Descartar».

Esta interaccion representa la anulacion que ya admite
`POST /v1/dinero/movimientos/{id}/anular` en etapa 1; no se agregan borrados
fisicos ni cambios al contrato. En esta maqueta todo sigue siendo en memoria.

Todo se ejecuta **en memoria**: sin API, clave, sesion, almacenamiento ni llamadas
al modelo. Recargar o «Reiniciar ejemplo» restablece los datos. El aviso superior
rotula la maqueta y contiene controles de revision; no forma parte del panel final.
Los tres ejemplos proceden del fixture de #176 (01, 04 y 22), con ortografia
legible; los importes no representan datos reales del usuario.

## Abrir local

Desde la raiz del checkout:

```powershell
py -3.12 -m http.server 5177 --bind 127.0.0.1 --directory docs/design/dinero/etapa-2
```

Abrir `http://localhost:5177/`. El servidor solo expone esta carpeta de maqueta.
Los recursos de marca y fuente son copias locales de los que ya usa el proyecto.
`assets/icon.png` y `assets/favicon.svg` proceden de `apps/web/public`;
`inter-latin.woff2` procede de `@fontsource-variable/inter` del lockfile actual.
Se incluye su licencia original en `assets/INTER-LICENSE.txt`.

## Verificacion realizada

- Sintaxis de `maqueta.js` y ESLint sobre ese archivo: correctos.
- `pnpm lint` y `pnpm build` del frontend actual: correctos, sin cambios en `apps/web`.
- Navegador: 375, 390, 768 y 1440 px, sin desbordamiento horizontal.
- Se comprobaron monto obligatorio, agrupacion invalida (`3,00`), dos decimales,
  periodo obligatorio y confirmacion con edicion a 3250.50 en el resumen de ejemplo.
- Escape cierra el dialogo y devuelve el foco; el descarte inicia en la accion segura.
- Descartar conserva la nota. Al resolver todos, desaparecen bandeja y contador.
- Eliminar un confirmado recalcula el total, conserva el historial y no borra
  la nota del Diario. Se probaron cancelar y confirmar la anulacion.
- Deteccion apagada y con fallo ocultan contador, bandeja y aviso del Diario.
- Consola sin errores ni advertencias al terminar la revision.

Capturas de la maqueta (no de integracion con datos reales):
[escritorio 1440](escritorio-1440.jpg), [celular 375](celular-375.jpg) y
[formulario movil](revisar-celular-375.jpg).
Tras la revision de Inversión: [eliminar en escritorio](resumen-eliminar-1440.jpg),
[eliminar en celular](resumen-eliminar-375.jpg) y
[confirmacion de anulacion movil](eliminar-concepto-375.jpg).
Se verifico 3000 → cancelar → 3000, y 3000 → anular → 0, con original
en historial y nota del Diario conservada. Escape no anula. En celular, el boton
Eliminar queda visible sin desplazamiento horizontal de la tabla.

## Direccion visual

Se conserva la paleta de `dashboard.css` y la composicion de Dinero de etapa 1:
verde bosque, fondo marfil, acciones petroleo, marca canonica y navegacion lateral.
El enlace externo de referencia del issue no fue accesible; se reviso la copia
versionada `docs/design/dinero/etapa-1/hato-escritorio.png` y el frontend actual.
Se consultaron las guias Modern Web Guidance `dialog` y `card` mediante la CLI
oficial antes de escribir la maqueta. El servicio de grafo local no respondio;
se usaron busqueda local y lecturas del codigo existente.

## Pendiente tras la aprobacion

- Integrar la bandeja y contador en el panel autenticado con la API de #176.
- Conectar ediciones/confirmacion/descarte reales y refresco de las cuentas/ficha.
- Aviso del Diario cuando la generacion asincrona termine, sin inventar resultados.
- Integracion del asistente y pruebas de igualdad de confirmacion entre panel y chat.
- Pruebas de API simulada y real local, aislamiento y estados de red.

La aprobacion del paso 0 de #177 ya fue recibida. No se habilita la deteccion
real ni se declara terminado el issue: la bandeja autenticada, su conexion al
Diario y las acciones desde el asistente siguen pendientes. Este avance se
entrega como PR de maqueta para revision; no cierra #177.
