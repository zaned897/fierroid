"""Script de evaluación de dimensiones (#78), contra el ejemplo ficticio."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

CARPETA = Path(__file__).resolve().parents[1]
VERDAD = CARPETA / "ejemplo" / "verdad_ficticia.csv"
PRED = CARPETA / "ejemplo" / "predicciones_ficticias.csv"


def _cargar():
    spec = importlib.util.spec_from_file_location(
        "evaluar_dimensiones", CARPETA / "evaluar_dimensiones.py"
    )
    modulo = importlib.util.module_from_spec(spec)
    # dataclasses necesita ver el módulo registrado antes de ejecutarlo.
    sys.modules[spec.name] = modulo
    spec.loader.exec_module(modulo)
    return modulo


ev = _cargar()


def _filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _medida(reporte, nombre: str):
    return next(m for m in reporte.medidas if m.medida == nombre)


@pytest.fixture
def reporte():
    return ev.evaluar(_filas(VERDAD), _filas(PRED))


def test_mae_y_error_relativo_calculados_a_mano(reporte) -> None:
    lon = _medida(reporte, "longitud")
    # T01 |154-150|=4, T02 |157-160|=3, T03 |150-145|=5
    assert lon.mae_cm == pytest.approx(4.0)
    assert lon.error_relativo_medio == pytest.approx((4 / 150 + 3 / 160 + 5 / 145) / 3)
    alz = _medida(reporte, "alzada")
    # T01 |128-130|=2, T02 |138-135|=3
    assert alz.mae_cm == pytest.approx(2.5)


def test_cobertura_cuenta_rechazos(reporte) -> None:
    lon = _medida(reporte, "longitud")
    assert (lon.tomas_elegibles, lon.con_prediccion, lon.rechazadas) == (4, 3, 1)
    assert lon.cobertura == pytest.approx(0.75)
    alz = _medida(reporte, "alzada")
    assert (alz.con_prediccion, alz.rechazadas) == (2, 2)
    assert alz.cobertura == pytest.approx(0.5)


def test_separa_segmentacion_de_escala(reporte) -> None:
    lon = _medida(reporte, "longitud")
    # px_pred 770 vs anotado 755 a 5 px/cm -> 3 cm de segmentación;
    # anotado 755/5 = 151 vs manual 150 -> 1 cm de escala.
    assert lon.pares_para_separar == 1
    assert lon.mae_segmentacion_cm == pytest.approx(3.0)
    assert lon.mae_escala_cm == pytest.approx(1.0)


def test_tomas_no_elegibles_no_cuentan(reporte) -> None:
    assert reporte.tomas_no_elegibles == 2  # T04 sin referencia, T05 ocluida
    assert reporte.violaciones == []


def test_marca_ejemplo_ficticio_e_insuficiente(reporte) -> None:
    assert reporte.hay_datos_ficticios
    assert not reporte.suficiente  # 3 pares < 20


def test_cm_inventados_sin_referencia_son_violacion() -> None:
    verdad = _filas(VERDAD)
    pred = _filas(PRED)
    for p in pred:
        if p["toma_id"] in ("T04", "T05"):  # sin referencia / ocluida
            p["longitud_cm_pred"] = "155"
    reporte = ev.evaluar(verdad, pred)
    assert len(reporte.violaciones) == 2
    assert "T04" in reporte.violaciones[0] and "no disponible" in reporte.violaciones[0]


def test_cli_sale_1_con_violaciones(tmp_path) -> None:
    pred = _filas(PRED)
    pred[4]["alzada_cm_pred"] = "131"  # T05, ocluida
    ruta = tmp_path / "pred.csv"
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(pred[0]))
        w.writeheader()
        w.writerows(pred)
    assert ev.main(["--verdad", str(VERDAD), "--predicciones", str(ruta)]) == 1


def test_cli_json(capsys) -> None:
    assert ev.main(["--verdad", str(VERDAD), "--predicciones", str(PRED), "--json"]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["suficiente"] is False
    assert datos["hay_datos_ficticios"] is True


def test_cli_falta_columna_sale_2(tmp_path, capsys) -> None:
    ruta = tmp_path / "pred.csv"
    ruta.write_text("toma_id,longitud_cm_pred\nT01,150\n", encoding="utf-8")
    assert ev.main(["--verdad", str(VERDAD), "--predicciones", str(ruta)]) == 2
    assert "alzada_cm_pred" in capsys.readouterr().err


def test_numero_invalido_sale_2(tmp_path) -> None:
    ruta = tmp_path / "pred.csv"
    ruta.write_text("toma_id,longitud_cm_pred,alzada_cm_pred\nT01,abc,\n", encoding="utf-8")
    assert ev.main(["--verdad", str(VERDAD), "--predicciones", str(ruta)]) == 2


def test_toma_repetida_sale_2(tmp_path) -> None:
    ruta = tmp_path / "pred.csv"
    ruta.write_text(
        "toma_id,longitud_cm_pred,alzada_cm_pred\nT01,150,\nT01,151,\n", encoding="utf-8"
    )
    assert ev.main(["--verdad", str(VERDAD), "--predicciones", str(ruta)]) == 2
