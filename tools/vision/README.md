# Vision: evaluación de dimensiones

`evaluar_dimensiones.py` compara las dimensiones que estima Vision (longitud y alzada) contra
medidas hechas a mano y calcula MAE, error relativo y cobertura. Solo usa la biblioteca estándar.

El protocolo, el formato de los CSV y el umbral propuesto están en
[`docs/vision-dimensiones-protocolo.md`](../../docs/vision-dimensiones-protocolo.md).

```bash
python tools/vision/evaluar_dimensiones.py \
  --verdad tools/vision/ejemplo/verdad_ficticia.csv \
  --predicciones tools/vision/ejemplo/predicciones_ficticias.csv
pytest tools/vision -q
```

`ejemplo/` es **ficticio**: sirve solo para probar el script. No es una medición.
