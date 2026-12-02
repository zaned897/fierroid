"""Evalúa estimaciones de dimensiones corporales contra medidas manuales (spike #78).

Solo biblioteca estándar. Lee dos CSV, los empareja por `toma_id` e informa, para
cada medida (longitud y alzada), cuántas tomas se evaluaron, la cobertura, el MAE
en cm y el error relativo. Si las predicciones traen columnas en píxeles, separa el
error de segmentación del error de escala.

Regla dura: si la toma no tiene referencia visible, el animal está ocluido o está
fuera de plano, la predicción **debe** venir vacía ("no disponible"). Un número en
esa toma son centímetros inventados: el script lo reporta como violación y sale
con código 1.

Uso::

    python tools/vision/evaluar_dimensiones.py \\
        --verdad tools/vision/ejemplo/verdad_ficticia.csv \\
        --predicciones tools/vision/ejemplo/predicciones_ficticias.csv

Formato de los archivos: `docs/vision-dimensiones-protocolo.md` §5.

Códigos de salida: 0 = evaluado sin violaciones; 1 = hay violaciones; 2 = error
en los archivos de entrada.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

MEDIDAS = ("longitud", "alzada")
MINIMO_PARES_VALIDOS = 20

COLUMNAS_VERDAD = (
    "toma_id",
    "arete",
    "fecha",
    "camara",
    "distancia_m",
    "referencia_visible",
    "ocluido",
    "fuera_de_plano",
    "longitud_cm_manual",
    "alzada_cm_manual",
    "medido_por",
    "ficticio",
)
COLUMNAS_PREDICCION = ("toma_id", "longitud_cm_pred", "alzada_cm_pred")


class EntradaInvalida(ValueError):
    """Un archivo no cumple el formato documentado."""


@dataclass
class ResultadoMedida:
    medida: str
    tomas_elegibles: int = 0
    con_prediccion: int = 0
    rechazadas: int = 0
    cobertura: float | None = None
    mae_cm: float | None = None
    error_relativo_medio: float | None = None
    error_abs_p90_cm: float | None = None
    mae_segmentacion_cm: float | None = None
    mae_escala_cm: float | None = None
    pares_para_separar: int = 0


@dataclass
class Reporte:
    medidas: list[ResultadoMedida]
    tomas_totales: int
    tomas_no_elegibles: int
    violaciones: list[str] = field(default_factory=list)
    sin_prediccion: list[str] = field(default_factory=list)
    hay_datos_ficticios: bool = False
    pares_validos_minimos: int = MINIMO_PARES_VALIDOS

    @property
    def suficiente(self) -> bool:
        return all(m.con_prediccion >= self.pares_validos_minimos for m in self.medidas)


def _si(valor: str) -> bool:
    v = valor.strip().lower()
    if v in ("si", "sí", "1", "true"):
        return True
    if v in ("no", "0", "false"):
        return False
    raise EntradaInvalida(f"se esperaba si/no y llegó {valor!r}")


def _numero(valor: str | None, *, campo: str, toma: str) -> float | None:
    if valor is None or not valor.strip():
        return None
    try:
        n = float(valor)
    except ValueError as exc:
        raise EntradaInvalida(f"toma {toma}: {campo} no es número ({valor!r})") from exc
    if n <= 0:
        raise EntradaInvalida(f"toma {toma}: {campo} debe ser mayor que 0 ({valor!r})")
    return n


def _leer(ruta: Path, requeridas: tuple[str, ...]) -> list[dict[str, str]]:
    with ruta.open(newline="", encoding="utf-8") as f:
        lector = csv.DictReader(f)
        faltan = [c for c in requeridas if c not in (lector.fieldnames or [])]
        if faltan:
            raise EntradaInvalida(f"{ruta}: faltan columnas {', '.join(faltan)}")
        filas = list(lector)
    ids = [f["toma_id"] for f in filas]
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    if repetidos:
        raise EntradaInvalida(f"{ruta}: toma_id repetido: {', '.join(repetidos)}")
    return filas


def _p90(valores: list[float]) -> float:
    if len(valores) == 1:
        return valores[0]
    return statistics.quantiles(valores, n=10, method="inclusive")[-1]


def evaluar(verdad: list[dict[str, str]], predicciones: list[dict[str, str]]) -> Reporte:
    pred_por_toma = {p["toma_id"]: p for p in predicciones}
    reporte = Reporte(
        medidas=[ResultadoMedida(m) for m in MEDIDAS],
        tomas_totales=len(verdad),
        tomas_no_elegibles=0,
    )
    errores: dict[str, list[float]] = {m: [] for m in MEDIDAS}
    relativos: dict[str, list[float]] = {m: [] for m in MEDIDAS}
    seg: dict[str, list[float]] = {m: [] for m in MEDIDAS}
    esc: dict[str, list[float]] = {m: [] for m in MEDIDAS}

    for fila in verdad:
        toma = fila["toma_id"]
        if _si(fila["ficticio"]):
            reporte.hay_datos_ficticios = True
        elegible = (
            _si(fila["referencia_visible"])
            and not _si(fila["ocluido"])
            and not _si(fila["fuera_de_plano"])
        )
        pred = pred_por_toma.get(toma)
        if pred is None:
            reporte.sin_prediccion.append(toma)
        if not elegible:
            reporte.tomas_no_elegibles += 1
            for m in MEDIDAS:
                if pred is not None and _numero(
                    pred.get(f"{m}_cm_pred"), campo=f"{m}_cm_pred", toma=toma
                ):
                    reporte.violaciones.append(
                        f"toma {toma}: {m} predicha sin referencia válida "
                        "(debe ser 'no disponible')"
                    )
            continue

        for res in reporte.medidas:
            m = res.medida
            manual = _numero(fila[f"{m}_cm_manual"], campo=f"{m}_cm_manual", toma=toma)
            if manual is None:
                # Toma válida sin medida manual de esta dimensión: no cuenta para ella.
                continue
            res.tomas_elegibles += 1
            if pred is None:
                res.rechazadas += 1
                continue
            valor = _numero(pred.get(f"{m}_cm_pred"), campo=f"{m}_cm_pred", toma=toma)
            if valor is None:
                res.rechazadas += 1
                continue
            res.con_prediccion += 1
            errores[m].append(abs(valor - manual))
            relativos[m].append(abs(valor - manual) / manual)

            # Separación de errores: solo si vienen las tres columnas en píxeles.
            px_pred = _numero(pred.get(f"{m}_px_pred"), campo=f"{m}_px_pred", toma=toma)
            px_anot = _numero(pred.get(f"{m}_px_anotado"), campo=f"{m}_px_anotado", toma=toma)
            px_cm = _numero(pred.get("px_por_cm"), campo="px_por_cm", toma=toma)
            if px_pred is not None and px_anot is not None and px_cm is not None:
                res.pares_para_separar += 1
                seg[m].append(abs(px_pred - px_anot) / px_cm)
                esc[m].append(abs(px_anot / px_cm - manual))

    for res in reporte.medidas:
        m = res.medida
        if res.tomas_elegibles:
            res.cobertura = res.con_prediccion / res.tomas_elegibles
        if errores[m]:
            res.mae_cm = statistics.fmean(errores[m])
            res.error_relativo_medio = statistics.fmean(relativos[m])
            res.error_abs_p90_cm = _p90(errores[m])
        if seg[m]:
            res.mae_segmentacion_cm = statistics.fmean(seg[m])
            res.mae_escala_cm = statistics.fmean(esc[m])
    return reporte


def _fmt(valor: float | None, unidad: str = "", pct: bool = False) -> str:
    if valor is None:
        return "—"
    return f"{valor * 100:.1f} %" if pct else f"{valor:.2f}{unidad}"


def imprimir(reporte: Reporte) -> None:
    if reporte.hay_datos_ficticios:
        print("AVISO: hay tomas marcadas como ficticias. Esto NO es una medición.\n")
    print(
        f"Tomas: {reporte.tomas_totales} · no elegibles (sin referencia, ocluidas "
        f"o fuera de plano): {reporte.tomas_no_elegibles}"
    )
    for r in reporte.medidas:
        print(f"\n[{r.medida}]")
        print(f"  tomas elegibles con medida manual: {r.tomas_elegibles}")
        print(f"  con predicción: {r.con_prediccion} · rechazadas: {r.rechazadas}")
        print(f"  cobertura: {_fmt(r.cobertura, pct=True)}")
        print(f"  MAE: {_fmt(r.mae_cm, ' cm')} · P90 error abs: {_fmt(r.error_abs_p90_cm, ' cm')}")
        print(f"  error relativo medio: {_fmt(r.error_relativo_medio, pct=True)}")
        if r.pares_para_separar:
            print(
                f"  separado en {r.pares_para_separar} tomas -> segmentación: "
                f"{_fmt(r.mae_segmentacion_cm, ' cm')} · escala: {_fmt(r.mae_escala_cm, ' cm')}"
            )
    if not reporte.suficiente:
        print(
            f"\nINSUFICIENTE: hacen falta al menos {reporte.pares_validos_minimos} pares "
            "válidos por medida para hablar de resultado."
        )
    if reporte.sin_prediccion:
        print(f"\nTomas sin fila de predicción: {', '.join(reporte.sin_prediccion)}")
    if reporte.violaciones:
        print("\nVIOLACIONES (cm inventados):")
        for v in reporte.violaciones:
            print(f"  - {v}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--verdad", type=Path, required=True, help="CSV de medidas manuales")
    parser.add_argument("--predicciones", type=Path, required=True, help="CSV de predicciones")
    parser.add_argument("--json", action="store_true", help="salida en JSON")
    args = parser.parse_args(argv)
    try:
        reporte = evaluar(
            _leer(args.verdad, COLUMNAS_VERDAD),
            _leer(args.predicciones, COLUMNAS_PREDICCION),
        )
    except (OSError, EntradaInvalida) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        datos = asdict(reporte) | {"suficiente": reporte.suficiente}
        print(json.dumps(datos, ensure_ascii=False, indent=2))
    else:
        imprimir(reporte)
    return 1 if reporte.violaciones else 0


if __name__ == "__main__":
    sys.exit(main())
