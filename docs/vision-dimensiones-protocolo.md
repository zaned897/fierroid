# Protocolo: medir dimensiones corporales con cámara (spike #78)

Estado: protocolo y herramienta de evaluación. **Todavía no hay ninguna medición real.**
Ningún número de este documento es un resultado. Relacionado: #77 (reproducibilidad de la
segmentación).

## 0. Qué se quiere saber

Si una cámara fija, con una referencia de tamaño conocido dentro de la foto, mide la **longitud
corporal** y la **alzada a la cruz** con un error lo bastante chico para mostrárselo al ganadero.

Hasta que este protocolo dé un resultado aprobado, Vision no muestra centímetros. Hoy
`VisionPremium.jsx` ya presenta «Estimar medidas» como *Por validar*; se queda así.

Regla que no cambia:

> **Sin referencia visible, con el animal ocluido o fuera de plano → «no disponible».
> Nunca centímetros inventados.**

Las mediciones del experimento se guardan aparte. Nada de esto escribe en `readings`.

## 1. Cámara

| Parámetro | Valor | Por qué |
|---|---|---|
| Posición | Lateral, perpendicular al costado del animal | Longitud y alzada se ven de perfil |
| Altura del lente | A media altura del animal (~1.0–1.2 m en bovino adulto); queda anotada | El eje óptico horizontal reduce la distorsión de perspectiva arriba y abajo |
| Distancia | 3–5 m al plano de la manga, medida con flexómetro o medidor láser y anotada por toma | Lo bastante lejos para que quepa el animal completo sin gran angular |
| Lente | Focal fija y sin zoom. Evitar gran angular (campo de visión horizontal mayor a ~70°) | El zoom cambia la calibración; el gran angular deforma las orillas |
| Montaje | Fijo en un poste o tripié que no se mueva entre tomas | Una cámara que se mueve cambia la escala |
| Exposición | Sin contraluz; anotar si la toma fue con sol directo o sombra | Las sombras duras confunden la segmentación |

## 2. Referencia de tamaño y plano

- **Objeto de referencia:** una regla rígida de 1.00 m con marcas cada 10 cm, o un tablero de
  ajedrez impreso y rígido (por ejemplo, 8 × 6 cuadros de 50 mm). Va fijo al barandal de la manga,
  **en el plano del costado del animal** y visible completo en cada foto.
- **Por qué importa el plano:** la escala en px/cm solo vale para objetos a la misma distancia que la
  referencia. Si el costado del animal queda Δd más cerca o más lejos que la referencia, el error de
  escala es aproximadamente Δd / d. Por ejemplo, 15 cm de diferencia a 4 m dan ≈ 3.8 % de error.
  La manga limita cuánto se puede mover el animal hacia los lados. Hay que medir y anotar el ancho de
  la manga.
- Si la referencia no se ve completa o está borrosa, la toma **no es elegible**.

## 3. Calibración y distorsión

1. **Una vez por cámara y lente:** tomar 15–20 fotos del tablero de ajedrez en distintas posiciones e
   inclinaciones y calcular los parámetros intrínsecos y la distorsión (procedimiento estándar de
   calibración de cámara, por ejemplo con OpenCV).
2. Guardar el archivo de calibración con un id (`cam-lateral-01-cal-2026-12`) que la herramienta de
   segmentación (#77) aplica a cada foto **antes** de medir.
3. Si se cambia el lente, la resolución o el enfoque, la calibración se repite y cambia el id.

## 4. Condiciones de rechazo («no disponible»)

Una toma se marca como no elegible, y la predicción **debe** venir vacía, si pasa cualquiera de estas:

| Condición | Columna en el CSV |
|---|---|
| La referencia no se ve completa o está borrosa | `referencia_visible = no` |
| Animal ocluido: barrotes sobre los puntos de medida, otro animal, una persona | `ocluido = si` |
| Animal fuera de plano: girado, con la cabeza de lado, recargado en el barandal o sin las cuatro patas apoyadas | `fuera_de_plano = si` |

El script trata un número en esas tomas como **violación**: lo reporta y sale con código 1.

## 5. Formato de los datos

Dos CSV en UTF-8 con encabezado, emparejados por `toma_id`.

### Verdad de campo (medidas manuales): `verdad.csv`

| Columna | Tipo | Descripción |
|---|---|---|
| `toma_id` | texto único | Id de la foto, por ejemplo `2026-12-15-cam01-0007` |
| `arete` | texto | Número del arete (FDX-B) del animal |
| `fecha` | ISO 8601 con zona | Momento de la foto |
| `camara` | texto | Id de la cámara y de su calibración |
| `distancia_m` | número | Distancia medida del lente al plano de la manga |
| `referencia_visible` | si/no | §2 |
| `ocluido` | si/no | §4 |
| `fuera_de_plano` | si/no | §4 |
| `longitud_cm_manual` | número > 0 o vacío | Longitud corporal medida a mano (§6) |
| `alzada_cm_manual` | número > 0 o vacío | Alzada a la cruz medida a mano (§6) |
| `medido_por` | texto | Quién midió |
| `ficticio` | si/no | `si` solo en el ejemplo de prueba |

### Predicciones: `predicciones.csv`

| Columna | Obligatoria | Descripción |
|---|---|---|
| `toma_id` | sí | Igual que en la verdad de campo |
| `longitud_cm_pred`, `alzada_cm_pred` | sí | Vacío = «no disponible» (rechazada por el modelo) |
| `longitud_px_pred`, `alzada_px_pred` | no | Medida en píxeles que salió de la máscara |
| `longitud_px_anotado`, `alzada_px_anotado` | no | La misma medida marcada a mano sobre la foto |
| `px_por_cm` | no | Escala sacada de la referencia en esa foto |

Si vienen las tres columnas en píxeles, el script **separa el error**:

- **Segmentación** = |px_pred − px_anotado| / px_por_cm: cuánto se equivoca la máscara.
- **Escala** = |px_anotado / px_por_cm − medida manual|: cuánto se equivoca la conversión a cm
  (perspectiva, calibración, plano), aunque la máscara fuera perfecta.

Ejemplo ficticio para probar el script: `tools/vision/ejemplo/`. Cada fila dice `ficticio = si` y los
aretes son `FICTICIO-00X`.

## 6. Medidas manuales emparejadas

- **Longitud corporal:** de la punta del encuentro (articulación del hombro) a la punta del isquion,
  con bastón zoométrico o cinta rígida, del mismo lado que fotografió la cámara.
- **Alzada a la cruz:** del piso a la parte más alta de la cruz, con bastón zoométrico y el animal
  parado sobre piso plano.
- Se mide **en la misma pasada que la foto**, con el animal detenido en la manga.
- **Repetibilidad humana:** en 5 animales, dos personas miden cada uno por separado. La diferencia
  entre ellas es el error del método manual. Ninguna cámara puede demostrar que lo hace mejor que
  eso, así que el umbral (§8) no debe quedar por debajo.

## 7. Conjunto mínimo

- **20 pares válidos por medida** (toma elegible + medida manual + predicción). Con menos, el script
  dice *INSUFICIENTE* y no se habla de resultado.
- Que los 20 pares sean de **al menos 15 animales distintos**. Veinte fotos del mismo animal no
  dicen nada del hato.
- Para llegar a 20 válidos hay que planear unas **30 tomas**: algunas van a salir ocluidas o fuera
  de plano.

## 8. Umbral de aceptación propuesto (lo aprueba el dueño)

Se puede llamar «medición de producto» solo si, con ≥ 20 pares válidos por medida, se cumple **todo**
esto:

| Criterio | Longitud | Alzada |
|---|---|---|
| Error relativo medio | ≤ 5 % | ≤ 5 % |
| Error absoluto P90 | ≤ 8 cm | ≤ 6 cm |
| Cobertura (predichas / elegibles) | ≥ 70 % | ≥ 70 % |
| Violaciones (cm sin referencia válida) | 0 | 0 |

Y el umbral no puede ser más estricto que la repetibilidad humana medida en §6. Si dos personas
difieren 4 cm, pedirle 2 cm a la cámara no tiene sentido.

Esta es una **propuesta inicial** para tener una meta medible. El dueño la aprueba o la ajusta en el
PR antes de juntar datos.

## 9. Cómo correr la evaluación

```bash
python tools/vision/evaluar_dimensiones.py --verdad verdad.csv --predicciones predicciones.csv
python tools/vision/evaluar_dimensiones.py --verdad verdad.csv --predicciones predicciones.csv --json
pytest tools/vision -q
```

Salida: tomas totales y no elegibles; por medida, elegibles, cobertura, MAE, P90 y error relativo
(y su separación si vienen las columnas en píxeles); aviso de *INSUFICIENTE*, de datos ficticios y
de violaciones. Código de salida: 0 = evaluado, 1 = violaciones, 2 = archivos mal formados.

## 10. Tarea de captura (pendiente: no hay material propio)

| Qué | Detalle |
|---|---|
| Fotos | ~30 tomas laterales en la manga con la cámara fija (§1), la referencia en el plano (§2) y la calibración hecha (§3) |
| Animales | ≥ 15 animales distintos, de varios tamaños |
| Medidas manuales | Longitud y alzada de cada animal fotografiado, en la misma pasada (§6); en 5 animales, también por una segunda persona |
| Quién | Campo/mecánica (Arturo y Miguel, según `docs/team-plan.md`), con el ganadero manejando el animal |
| Equipo | Cámara con focal fija, tripié o poste, regla o tablero de referencia, bastón zoométrico, flexómetro. **No se compra nada en este spike**: si algo falta, se anota como dependencia |
| Permisos | Autorización del dueño del rancho para fotografiar. Las fotos **no se suben al repo**; solo los CSV |
| Entrega | `verdad.csv` lleno en campo, más las fotos en el almacenamiento que decida el dueño. Después, #77 genera `predicciones.csv` y se corre §9 |

Hasta que se haga esta captura, **no hay resultado que reportar**.
