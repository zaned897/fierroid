# Mapa de versiones

Qué entra en v1.0 (MVP), qué pasa a v1.1 y qué podría ir en un plan de pago.
Corte del **8 de diciembre de 2026**, con los 41 issues abiertos a esa fecha.
Es una **propuesta**: los milestones y el tag los crea el dueño ([#233](https://github.com/zaned897/fierroid/issues/233)).

## Las fechas que mandan

- **Vie 18 dic:** se congelan los despliegues. Lo que no esté en `production` ese día pasa a enero.
- **Producción hoy** es el commit [`c7b877d`](https://github.com/zaned897/fierroid/commit/c7b877d) (30 nov, merge de [#206](https://github.com/zaned897/fierroid/pull/206)). `stage` está en el mismo commit.
- **`main` va 9 commits adelante de producción.** Falta promover el Diario del rancho y su búsqueda ([#191](https://github.com/zaned897/fierroid/pull/191), [#192](https://github.com/zaned897/fierroid/pull/192), [#222](https://github.com/zaned897/fierroid/pull/222)) y un cambio de documentación de infraestructura ([#218](https://github.com/zaned897/fierroid/pull/218)).

## Qué significa cada versión

| Versión | Qué entra |
|---|---|
| **v1.0 · MVP (18 dic)** | Lo que ya está en producción, más lo que tiene PR abierto y puede fusionarse y promoverse antes del congelamiento |
| **v1.1 · enero** | Lo que falta del MVP y no llega: sobre todo la estación con hardware real y Dinero etapas 2 y 3 |
| **Plan** | Funciones que podrían ir en un plan de pago: Fierro Vision, IA con costo por uso y las ideas de [#93](https://github.com/zaned897/fierroid/issues/93). Sin precios |
| **Sin versión** | Ideas o decisiones sin cerrar, deudas que solo se activan con volumen y trabajo de otro repositorio |

## Ya en producción (base de v1.0.0)

Lo que corre hoy en `production` (`c7b877d`), con el PR que lo metió. Los PRs se fusionan con squash, así que el PR es la referencia; el commit de producción es el de arriba.

| Área | Qué hay | PRs |
|---|---|---|
| Home público | Portada, barra, carrusel "Más que una báscula", secciones, Fierro Vision como vista previa, lista de espera con límite y copia a Google Sheets | [#91](https://github.com/zaned897/fierroid/pull/91), [#100](https://github.com/zaned897/fierroid/pull/100), [#108](https://github.com/zaned897/fierroid/pull/108), [#117](https://github.com/zaned897/fierroid/pull/117), [#118](https://github.com/zaned897/fierroid/pull/118), [#135](https://github.com/zaned897/fierroid/pull/135), [#138](https://github.com/zaned897/fierroid/pull/138), [#161](https://github.com/zaned897/fierroid/pull/161), [#163](https://github.com/zaned897/fierroid/pull/163), [#202](https://github.com/zaned897/fierroid/pull/202) |
| Acceso | Inicio de sesión con Google, API keys revocables y aislamiento por organización | [#12](https://github.com/zaned897/fierroid/pull/12), [#15](https://github.com/zaned897/fierroid/pull/15), [#16](https://github.com/zaned897/fierroid/pull/16), [#86](https://github.com/zaned897/fierroid/pull/86) |
| Administración | API y panel de superusuario: organizaciones, ranchos, estaciones y usuarios | [#55](https://github.com/zaned897/fierroid/pull/55), [#56](https://github.com/zaned897/fierroid/pull/56) |
| Animales | Fichas con foto, evolución del peso, atípicos, ganancia diaria y bitácora por animal | [#17](https://github.com/zaned897/fierroid/pull/17), [#69](https://github.com/zaned897/fierroid/pull/69), [#70](https://github.com/zaned897/fierroid/pull/70), [#83](https://github.com/zaned897/fierroid/pull/83), [#87](https://github.com/zaned897/fierroid/pull/87), [#133](https://github.com/zaned897/fierroid/pull/133), [#134](https://github.com/zaned897/fierroid/pull/134) |
| Panel | "Para revisar", estado de las estaciones y lista para el comprador | [#109](https://github.com/zaned897/fierroid/pull/109) |
| Asistente | "Pregúntale a tu hato" con Claude y rancho demo | [#112](https://github.com/zaned897/fierroid/pull/112), [#116](https://github.com/zaned897/fierroid/pull/116), [#206](https://github.com/zaned897/fierroid/pull/206) |
| Dinero · etapa 1 | Compras, ventas, gastos y precio del kilo; cuentas por vaca y del hato | [#195](https://github.com/zaned897/fierroid/pull/195), [#199](https://github.com/zaned897/fierroid/pull/199), [#204](https://github.com/zaned897/fierroid/pull/204), [#205](https://github.com/zaned897/fierroid/pull/205), [#217](https://github.com/zaned897/fierroid/pull/217) |
| Estación (software) | Outbox persistente, servicio systemd, sync por 4G con ACK, aretes ISO 11784, emparejar arete y peso, heartbeat con salud. Está en el repo y en la API; todavía no corre en una estación con hardware real | [#101](https://github.com/zaned897/fierroid/pull/101), [#196](https://github.com/zaned897/fierroid/pull/196)–[#198](https://github.com/zaned897/fierroid/pull/198), [#200](https://github.com/zaned897/fierroid/pull/200), [#201](https://github.com/zaned897/fierroid/pull/201) |
| Infraestructura | Vercel, Cloud Run, Neon, despliegue de la API desde GitHub Actions | [#25](https://github.com/zaned897/fierroid/pull/25), [#35](https://github.com/zaned897/fierroid/pull/35), [#136](https://github.com/zaned897/fierroid/pull/136), [#203](https://github.com/zaned897/fierroid/pull/203) |

## Issues abiertos

Cada issue abierto aparece una sola vez. "PR" es el PR abierto que lo resuelve, si existe.

### v1.0 · MVP (18 dic) — 10 issues

| # | Título | Etiquetas | PR | Por qué |
|---|---|---|---|---|
| [#233](https://github.com/zaned897/fierroid/issues/233) | [Docs] Mapa de versiones | documentation, nivel-1 | este | Es lo que decide el corte antes del congelamiento |
| [#151](https://github.com/zaned897/fierroid/issues/151) | Épica · Rediseño visual del home | web, branding | — | Se cierra con sus hijas #153, #155 y #156, que tienen PR. #158 está cerrado, pero sus PRs [#209](https://github.com/zaned897/fierroid/pull/209)–[#211](https://github.com/zaned897/fierroid/pull/211) siguen sin merge y también tienen que entrar antes del 18 dic |
| [#153](https://github.com/zaned897/fierroid/issues/153) | [Web] Rediseñar la portada (hero) del home | enhancement, web, branding | [#220](https://github.com/zaned897/fierroid/pull/220) (borrador) | El PR está sin conflictos; falta pasarlo a revisión |
| [#155](https://github.com/zaned897/fierroid/issues/155) | [Diseño] Imágenes del home con luz natural del norte de México | web, branding | [#219](https://github.com/zaned897/fierroid/pull/219) (borrador) | Mismo PR que #156; sin conflictos |
| [#156](https://github.com/zaned897/fierroid/issues/156) | [Diseño] Personas realistas en las imágenes | web, branding | [#219](https://github.com/zaned897/fierroid/pull/219) (borrador) | Mismo PR que #155 |
| [#128](https://github.com/zaned897/fierroid/issues/128) | [Web] Página de Fierro: imágenes reales e información del proyecto | web, nivel-2 | [#221](https://github.com/zaned897/fierroid/pull/221) | PR listo para revisión |
| [#148](https://github.com/zaned897/fierroid/issues/148) | [API] El asistente responde con el diario del rancho y cita cada entrada | enhancement, api | [#231](https://github.com/zaned897/fierroid/pull/231) | PR contra `main` sin conflictos; el Diario ya está en `main` y solo falta promoverlo |
| [#142](https://github.com/zaned897/fierroid/issues/142) | Épica · Diario del rancho multimodal | enhancement | — | La parte de texto entra en v1.0 (Diario y búsqueda en `main`, más #148). Los adjuntos (#144, #145) y la transcripción (#146) no llegan; conviene cerrar la épica en v1.0 y abrir una nueva con lo multimodal |
| [#58](https://github.com/zaned897/fierroid/issues/58) | Nadie ha entrado a stage todavía: falta cerrar el ciclo de login | api | — | No es código: es hacer y registrar un login real en stage y otro en producción antes de dar el MVP por bueno |
| [#79](https://github.com/zaned897/fierroid/issues/79) | [P2] Resumen del hato con métricas trazables | web, api | — | La lógica ya existe en `hato.py` para el asistente; falta exponerla en el panel. Si no hay PR para el 14 dic, pasa a v1.1 |

### v1.1 · enero — 19 issues

**La estación con hardware real.** La báscula todavía no se compra (#232, actualizado el 7 dic) y los drivers dependen de capturas del equipo, así que la estación no llega a campo antes del 18 dic. Los PRs de mecánica sí pueden fusionarse antes: son documentos, no despliegues.

| # | Título | Etiquetas | PR | Por qué |
|---|---|---|---|---|
| [#232](https://github.com/zaned897/fierroid/issues/232) | [Hardware] Validar la electrónica en banco y dejar listo el protocolo de la báscula | hardware, nivel-2 | — | Primer paso de la estación; la báscula aún no se compra |
| [#185](https://github.com/zaned897/fierroid/issues/185) | [Spike] Capturas golden del indicador y del lector FDX-B | edge, hardware, spike, bloqueado | — | Bloqueado hasta tener el equipo; desbloquea #186 y #187 |
| [#186](https://github.com/zaned897/fierroid/issues/186) | [Edge] Driver del indicador de la báscula (RS485) | edge, hardware, bloqueado | — | Depende de #185 |
| [#187](https://github.com/zaned897/fierroid/issues/187) | [Edge] Driver del lector fijo FDX-B por RS485 | edge, hardware, bloqueado | — | Depende de #185 |
| [#188](https://github.com/zaned897/fierroid/issues/188) | [Edge] Estación en el banco: imagen de la RPi, Tenda 4G y recorrido hasta el panel | edge, hardware, bloqueado | — | Depende de #186 y #187 |
| [#80](https://github.com/zaned897/fierroid/issues/80) | [P2 · Spike] Emparejamiento seguro estación–usuario | edge, spike, api | — | `POST /v1/readings` sigue sin autenticación (E0-T2). Debe estar resuelto antes de que una estación real escriba en producción |
| [#130](https://github.com/zaned897/fierroid/issues/130) | [Hardware] BOM v1 de la estación | hardware, bom, nivel-1 | — | Registro de compras de la estación; acompaña a #232 |
| [#212](https://github.com/zaned897/fierroid/issues/212) | [Mecánica] Relevamiento de gabinetes IP65/66 (E0-M1) | hardware, nivel-1 | [#223](https://github.com/zaned897/fierroid/pull/223) (aprobado) | Documento listo; solo falta el merge |
| [#213](https://github.com/zaned897/fierroid/issues/213) | [Mecánica] Relevamiento de la manga (E0-M2) | hardware, nivel-1 | — | Necesita visita a una manga real; sin asignar |
| [#214](https://github.com/zaned897/fierroid/issues/214) | [Mecánica] Sketch CAD v0 del layout interno (E0-M3) | hardware, nivel-2 | [#228](https://github.com/zaned897/fierroid/pull/228) | Depende de #212 |
| [#215](https://github.com/zaned897/fierroid/issues/215) | [Mecánica] Soporte regulable de la antena RFID (E1-M4) | hardware, nivel-2 | [#229](https://github.com/zaned897/fierroid/pull/229) | Depende de #213 para la altura de la oreja |
| [#98](https://github.com/zaned897/fierroid/issues/98) | [G] Aviso cuando una estación deja de reportar | — | — | Solo sirve cuando haya estaciones en campo. La vista ya existe con el heartbeat (#201) |

**Dinero etapas 2 y 3.** La etapa 1 ya está en producción; cada etapa se cierra completa o no aparece en la interfaz ([#123](https://github.com/zaned897/fierroid/issues/123)).

| # | Título | Etiquetas | PR | Por qué |
|---|---|---|---|---|
| [#123](https://github.com/zaned897/fierroid/issues/123) | [Épica] Dinero por vaca, en etapas | finanzas, epica | — | Etapa 1 en producción; queda abierta por las etapas 2 y 3 |
| [#176](https://github.com/zaned897/fierroid/issues/176) | [Dinero · Etapa 2] API: de la nota al gasto propuesto | api, finanzas, bloqueado, ia, etapa-2 | — | Depende del Diario en producción; estimado de 5 a 7 días hábiles |
| [#177](https://github.com/zaned897/fierroid/issues/177) | [Dinero · Etapa 2] Web y asistente: bandeja "Por confirmar" | web, finanzas, bloqueado, ia, etapa-2 | — | Depende de #176 |
| [#178](https://github.com/zaned897/fierroid/issues/178) | [Dinero · Etapa 3] API: referencias del rancho y retorno | api, finanzas, bloqueado, etapa-3 | — | Va después de la etapa 2 |
| [#179](https://github.com/zaned897/fierroid/issues/179) | [Dinero · Etapa 3] Web y asistente: "¿Está regresando?" | web, finanzas, bloqueado, ia, etapa-3 | — | Depende de #178 y de que el dueño apruebe la maqueta |

**Diario multimodal.**

| # | Título | Etiquetas | PR | Por qué |
|---|---|---|---|---|
| [#144](https://github.com/zaned897/fierroid/issues/144) | [API] Adjuntos de foto y audio en la bitácora | enhancement, api | [#193](https://github.com/zaned897/fierroid/pull/193) (borrador) | Borrador sin movimiento desde el 19 nov |
| [#145](https://github.com/zaned897/fierroid/issues/145) | [Web] Adjuntar foto y nota de voz en la bitácora | enhancement, web | [#194](https://github.com/zaned897/fierroid/pull/194) (borrador) | Depende de #144; su PR apunta a una rama de Codex, no a `main` |

### Plan — 7 issues

Hoy Fierro Vision es lo único que se presenta como premium (#93). Estos son los candidatos para un plan; los precios están fuera de alcance.

| # | Título | Etiquetas | PR | Por qué |
|---|---|---|---|---|
| [#77](https://github.com/zaned897/fierroid/issues/77) | [P1 · Spike] Segmentación YOLO reproducible y capacidades reales de Vision | web, spike | — | Base técnica de Fierro Vision, la función premium |
| [#78](https://github.com/zaned897/fierroid/issues/78) | [P2 · Spike] Experimento calibrado de dimensiones corporales | hardware, spike | [#226](https://github.com/zaned897/fierroid/pull/226) | Extensión de Vision; nada se vende como medición sin este experimento |
| [#146](https://github.com/zaned897/fierroid/issues/146) | [API] Transcripción y descripción automática de adjuntos | enhancement, api | — | IA con costo por uso; además depende de #144 |
| [#127](https://github.com/zaned897/fierroid/issues/127) | [P2] Resumen "¿cuánto dinero he perdido?" | web, finanzas | — | "La pregunta que vende"; usa las cuentas de la etapa 1 y el asistente |
| [#93](https://github.com/zaned897/fierroid/issues/93) | Épica · Más que una báscula: features nuevos | — | — | Agrupa las ideas candidatas; hoy dice que ninguna es premium, decisión que este mapa propone revisar |
| [#96](https://github.com/zaned897/fierroid/issues/96) | [E] Peso de venta: meta por lote y semanas estimadas | — | — | Proyección por validar; buena candidata para plan |
| [#97](https://github.com/zaned897/fierroid/issues/97) | [F · Spike] Aparte en la manga según el peso | — | [#225](https://github.com/zaned897/fierroid/pull/225) | Necesita hardware adicional en la manga; el spike puede fusionarse antes |

### Sin versión — 5 issues

| # | Título | Etiquetas | PR | Por qué |
|---|---|---|---|---|
| [#121](https://github.com/zaned897/fierroid/issues/121) | [Branding] Nombre comercial, logo y marca | branding | — | Decisión de negocio, no de versión |
| [#122](https://github.com/zaned897/fierroid/issues/122) | [Diseño] Quién se encarga del diseño | branding | [#227](https://github.com/zaned897/fierroid/pull/227) | Decisión de equipo; el PR es una propuesta |
| [#18](https://github.com/zaned897/fierroid/issues/18) | Migrar fotos de animales a almacenamiento de objetos | — | — | Se activa con volumen; a escala piloto las fotos caben en Postgres |
| [#19](https://github.com/zaned897/fierroid/issues/19) | Vigilar el tamaño del respaldo | — | — | Va con #18 |
| [#140](https://github.com/zaned897/fierroid/issues/140) | [Web] Bitelemetric: 502 del formulario de Contacto con Zoho | bug, web | — | Es del repo `bitelemetric_front_zn`, no de Fierro; conviene moverlo allá |

## Propuesta de milestones y primer tag

Para que el dueño los cree; este PR no crea nada en GitHub.

| Milestone | Fecha | Issues |
|---|---|---|
| `v1.0` | 18 dic 2026 | Los 10 de la sección v1.0 |
| `v1.1` | 31 ene 2027 (propuesta) | Los 19 de la sección v1.1 |
| `Plan` | sin fecha | Los 7 de la sección Plan |

Los de "Sin versión" se quedan sin milestone.

**Primer tag: `v1.0.0` sobre `c7b877d`**, lo que hay hoy en producción. Así queda marcado el punto de partida aunque el MVP crezca antes del 18 dic; lo que se promueva después sale como `v1.0.1`, `v1.0.2`, etc., y el corte del congelamiento queda en el último de esos.

```bash
git tag -a v1.0.0 c7b877d -m "Fierro v1.0.0: lo que está en producción el 8 dic 2026"
git push origin v1.0.0
```

## Cómo mantener este mapa

- Al cerrar un issue, quitar su fila.
- Al abrir uno, ponerlo en una sección con una línea de por qué.
- Cuando existan los milestones, la fuente de verdad pasa a ser GitHub y este documento se puede borrar.
