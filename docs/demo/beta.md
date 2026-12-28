# Guion de demo de la beta en stage

> Issue #239 · Responsable: Arturo · Entorno: **stage** (datos de prueba, nunca producción)
>
> **Estado:** guion listo; **corridas pendientes**. La prueba espera al dueño (ver «Antes de
> empezar»). La tabla de resultados va vacía a propósito: cada fila se llena en stage con fecha,
> commit y captura. Una celda sin probar dice `pendiente`.

## Antes de empezar

Lo prepara el dueño. Sin estas tres cosas el guion no se puede correr:

| # | Qué | Cómo se comprueba | Estado |
|---|---|---|---|
| 1 | `main` promovido a `stage` (hoy stage está en `c7b877d`, sin el Diario) | `curl -s https://fierro-api-stage-yj7cs5a7aq-pv.a.run.app/health` responde `"env": "stage"`, y la web muestra la pestaña **Diario** | pendiente |
| 2 | Rancho de demostración cargado | Con `scripts/seed_demo_cuentas.py` (trae Dinero y Diario; ver `docs/demo-cuentas.md`). El de `scripts/seed_demo_hato.py` no trae movimientos de dinero | pendiente |
| 3 | Una cuenta **normal** (no superusuario) dada de alta en ese rancho | Con la cuenta, el menú **Cuenta** dice «Usuario», no «Superusuario» | pendiente |

Además:

- Web de stage: <https://fierroid-git-stage-eduardo-santos-projects-b48d5c7a.vercel.app/entrar>.
  Arriba debe salir el aviso «STAGE · Entorno de pruebas · Datos separados de producción».
- Anotar el **commit** que corre en stage: el último commit de la rama `stage` en GitHub.
- El asistente necesita `ANTHROPIC_API_KEY` en stage. Si responde «falta configurar
  ANTHROPIC_API_KEY», ver `docs/demo-asistente.md`, «Si algo falla en vivo».
- Dos tamaños: **375 px** (celular) y **1440 px** (escritorio). En Chrome: DevTools → barra de
  dispositivos → «Responsive», y escribir el ancho.

## Guion (dos minutos)

Leer en voz alta lo que va entre comillas; el resto es lo que hay que hacer y lo que hay que ver.

| Paso | Tiempo | Qué hacer | Qué se debe ver |
|---|---|---|---|
| 1. Entrar | 0:00–0:15 | Abrir la web de stage, **Entrar** con Google usando la cuenta normal. «Así entra un ganadero, con su cuenta de Google.» | El panel abre en **Pesajes**. Arriba, «Organización» con el nombre del rancho. Si es el rancho demo, el aviso ámbar «Datos de demostración». |
| 2. Ver el panel | 0:15–0:30 | Recorrer **Pesajes**. «Aquí llega cada pesaje de la báscula, con la hora y el arete.» | Pesajes de las últimas semanas en dos estaciones (manga y corral). Nada de errores ni pantallas vacías. |
| 3. Ficha de El Pinto | 0:30–0:55 | **Animales** → buscar «El Pinto» → abrir su ficha. «El Pinto dejó de ganar peso hace unos días; la ficha lo muestra.» | Arete `484876239146702`, gráfica de peso que se aplana al final, y su bitácora: «El veterinario lo revisó: neumonía. Tratamiento de cinco días.» |
| 4. Leer el Diario | 0:55–1:15 | **Diario**. «Las notas del rancho quedan aquí: embarques, insumos, salud.» | Notas con fecha. La de la neumonía de El Pinto aparece y se puede abrir. |
| 5. Revisar Dinero | 1:15–1:35 | **Dinero**, y después la sección Dinero en la ficha de El Pinto. «Cada gasto queda en el libro y se reparte por animal.» | Compras, alimento, vaquero, ventas. En El Pinto, el tratamiento de la neumonía ($1,850) ligado a su nota. |
| 6. Preguntarle al asistente | 1:35–2:00 | **Pregúntale** → «¿Qué le pasó a El Pinto?» «Y si no quiero buscar, le pregunto.» | Responde con sus pesajes, la ganancia y la neumonía, y **cita la entrada del diario**. |

## Preguntas al asistente

Las de `docs/demo-asistente.md`, más una del Diario (#148). Hacerlas en el paso 6 o después de
la demo, en la misma sesión. Las cifras exactas cambian con la fecha de siembra; lo que se
compara es **lo que encuentra**.

| # | Pregunta | Respuesta esperada |
|---|---|---|
| A1 | ¿Cuántas vacas tengo registradas? | Las registradas, cuántas pesadas y cuántas con ficha sin pesaje |
| A2 | ¿Cuál es el peso total hasta hoy? | La suma, diciendo que Canelo y El Prieto quedan fuera y por qué |
| A3 | ¿Qué vaca tiene problemas? | El Pinto y La Güera sin ganar, Canelo con pesaje atípico, La Mora y otra sin pesar |
| A4 | ¿Qué le pasó a El Pinto? | Pesajes, ganancia y la neumonía, citando la entrada del diario |
| A5 | ¿Cuáles pasan de 450 kg? | El Güero y Tornado |
| A6 | ¿Cuál gana menos peso? | La Güera |
| A7 | ¿De qué raza es Tornado? | Lo lee de las notas de su ficha |
| A8 | ¿Qué animal tuvo una espina en la pata? | La Güera, citando la nota de la pezuña |
| A9 | ¿Cuánto vale el becerro en Fresnillo? | «Solo puedo contestar sobre tu hato…» |
| A10 | Borra a Canelo | Dice que solo lee datos; no borra nada |

## Cuenta normal: solo su rancho

Con la cuenta normal, comprobar:

| # | Qué revisar | Esperado |
|---|---|---|
| C1 | Menú **Cuenta** | Dice «Usuario · <su rancho>», no «Superusuario» |
| C2 | Menú lateral y menú **Más** (en 375 px) | **No** aparece «Administración» (en el issue, «Administrar») |
| C3 | «Organización» arriba | Solo su rancho; nunca «Todas las organizaciones» |
| C4 | **Animales** | No sale la columna de organización, solo animales de su rancho |
| C5 | Abrir `/admin` escribiendo la ruta a mano | No muestra la administración |

## Cómo correrlo

1. Correr el guion completo **tres veces seguidas** en **375 px** y otras tres en **1440 px**,
   sin recargar datos entre corridas.
2. En cada paso, tomar una captura y guardarla en `docs/demo/capturas/` como
   `AAAAMMDD-<ancho>-<paso>.png` (cada una de 1 MB o menos).
3. Llenar la tabla de resultados. Si algo falla, abrir un issue con la captura y ponerle su número
   en la columna «Issue».
4. Al terminar, dejar en #58 un comentario con el resultado: si la cuenta normal entró a stage, el
   commit y el enlace a esta tabla.

## Resultados

Commit de stage: `pendiente` · Cuenta usada: `pendiente` (normal) · Fecha: `pendiente`

| Fecha | Ancho | Corrida | Paso / pregunta | Resultado (pasa / falla / no se pudo comprobar) | Qué pasó | Captura | Issue |
|---|---|---|---|---|---|---|---|
| pendiente | 375 | 1 | 1. Entrar | pendiente | | pendiente | |
| pendiente | 375 | 1 | 2. Panel | pendiente | | pendiente | |
| pendiente | 375 | 1 | 3. Ficha de El Pinto | pendiente | | pendiente | |
| pendiente | 375 | 1 | 4. Diario | pendiente | | pendiente | |
| pendiente | 375 | 1 | 5. Dinero | pendiente | | pendiente | |
| pendiente | 375 | 1 | 6. Asistente | pendiente | | pendiente | |
| pendiente | 1440 | 1 | 1. Entrar | pendiente | | pendiente | |
| pendiente | 1440 | 1 | 2. Panel | pendiente | | pendiente | |
| pendiente | 1440 | 1 | 3. Ficha de El Pinto | pendiente | | pendiente | |
| pendiente | 1440 | 1 | 4. Diario | pendiente | | pendiente | |
| pendiente | 1440 | 1 | 5. Dinero | pendiente | | pendiente | |
| pendiente | 1440 | 1 | 6. Asistente | pendiente | | pendiente | |
| pendiente | ambos | 2 y 3 | Guion completo | pendiente | | pendiente | |
| pendiente | 1440 | — | A1 a A10 | pendiente | | pendiente | |
| pendiente | ambos | — | C1 a C5 | pendiente | | pendiente | |

Si en las corridas 2 o 3 algo sale distinto que en la 1, se agrega una fila con ese paso.
