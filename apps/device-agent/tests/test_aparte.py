"""Aparte en la manga (spike #97): corral por peso sin tocar la captura."""

from __future__ import annotations

import json
import logging

import pytest
from fierro_device import main as agente
from fierro_device.aparte import (
    Corral,
    IndicadorLog,
    RangosInvalidos,
    cargar_rangos,
    corral_para,
    indicar,
    validar_rangos,
)
from fierro_device.hardware import HardwareSample
from fierro_device.settings import Settings

A = Corral("A", 0.0, 250.0)
B = Corral("B", 250.0, 350.0)
C = Corral("C", 350.0, 900.0)
TRES = (A, B, C)


# --- función de rangos -----------------------------------------------------


@pytest.mark.parametrize(
    ("peso", "esperado"),
    [
        (0.0, "A"),  # min entra
        (249.99, "A"),
        (250.0, "B"),  # max no entra: el borde es del corral siguiente
        (349.9, "B"),
        (350.0, "C"),
        (899.9, "C"),
    ],
)
def test_bordes(peso: float, esperado: str) -> None:
    corral = corral_para(peso, TRES)
    assert corral is not None and corral.nombre == esperado


def test_sin_rangos_no_hay_corral() -> None:
    assert corral_para(300.0, ()) is None


@pytest.mark.parametrize("peso", [900.0, 1200.0, -1.0, float("nan"), float("inf")])
def test_fuera_de_todo_rango(peso: float) -> None:
    assert corral_para(peso, TRES) is None


def test_hueco_entre_rangos_no_se_rellena() -> None:
    assert corral_para(300.0, (A, C)) is None


def test_traslape_es_error() -> None:
    with pytest.raises(RangosInvalidos):
        validar_rangos((A, Corral("X", 200.0, 300.0)))


def test_min_mayor_o_igual_que_max_es_error() -> None:
    with pytest.raises(RangosInvalidos):
        validar_rangos((Corral("X", 300.0, 300.0),))


def test_valida_y_ordena() -> None:
    assert validar_rangos((C, A, B)) == TRES


# --- archivo de configuración ----------------------------------------------


def _escribir(tmp_path, datos) -> str:
    ruta = tmp_path / "corrales.json"
    ruta.write_text(json.dumps(datos) if not isinstance(datos, str) else datos)
    return str(ruta)


def test_carga_ultima_configuracion(tmp_path) -> None:
    ruta = _escribir(
        tmp_path,
        {
            "version": 3,
            "corrales": [
                {"nombre": "B", "min_kg": 250, "max_kg": 350},
                {"nombre": "A", "min_kg": 0, "max_kg": 250},
            ],
        },
    )
    assert cargar_rangos(ruta) == (A, B)


def test_sin_ruta_o_sin_archivo_no_hay_rangos(tmp_path) -> None:
    assert cargar_rangos("") == ()
    assert cargar_rangos(str(tmp_path / "nunca-llego.json")) == ()


@pytest.mark.parametrize(
    "contenido",
    [
        "{no es json",
        {"corrales": [{"nombre": "A", "min_kg": 0}]},  # falta max_kg
        {
            "corrales": [
                {"nombre": "A", "min_kg": 0, "max_kg": 300},
                {"nombre": "B", "min_kg": 250, "max_kg": 400},
            ]
        },  # traslape
        {"sin": "corrales"},
    ],
)
def test_configuracion_danada_no_se_adivina(tmp_path, caplog, contenido) -> None:
    with caplog.at_level(logging.ERROR, logger="fierro_device"):
        assert cargar_rangos(_escribir(tmp_path, contenido)) == ()
    assert "inválida" in caplog.text


# --- indicador ---------------------------------------------------------------


class IndicadorQueFalla:
    def mostrar(self, tag_id: str, peso_kg: float, corral: Corral | None) -> None:
        raise OSError("pantalla desconectada")


class IndicadorAnotador:
    def __init__(self) -> None:
        self.vistos: list[tuple[str, float, Corral | None]] = []

    def mostrar(self, tag_id: str, peso_kg: float, corral: Corral | None) -> None:
        self.vistos.append((tag_id, peso_kg, corral))


def test_sin_rangos_no_se_muestra_nada() -> None:
    anotador = IndicadorAnotador()
    assert indicar(anotador, (), "982000111111111", 300.0) is None
    assert anotador.vistos == []


def test_fuera_de_rango_se_muestra_sin_corral() -> None:
    anotador = IndicadorAnotador()
    assert indicar(anotador, TRES, "982000111111111", 1200.0) is None
    assert anotador.vistos == [("982000111111111", 1200.0, None)]


def test_error_del_indicador_no_se_propaga(caplog) -> None:
    with caplog.at_level(logging.ERROR, logger="fierro_device"):
        assert indicar(IndicadorQueFalla(), TRES, "982000111111111", 300.0) is None
    assert "falló el indicador" in caplog.text


def test_indicador_log_escribe_el_corral(caplog) -> None:
    with caplog.at_level(logging.INFO, logger="fierro_device"):
        IndicadorLog().mostrar("982000111111111", 300.0, B)
    assert "CORRAL B" in caplog.text


# --- integración con la captura ----------------------------------------------


class HardwareFijo:
    def __init__(self, tag_id: str, peso_kg: float) -> None:
        self._muestra = HardwareSample(tag_id, peso_kg, True, "test")

    def read(self) -> HardwareSample:
        return self._muestra


def _agente(tmp_path, rangos_path: str = "") -> agente.Agent:
    settings = Settings(
        device_id="rpi-test",
        db_path=str(tmp_path / "device.db"),
        api_url="http://127.0.0.1:9",
        mock_hw=True,
        poll_interval_s=0.01,
        sync_interval_s=0.0,
        sync_max_s=0.0,
        mock_interval_s=3600.0,
        scale_port="/dev/null",
        rfid_port="/dev/null",
        aparte_rangos_path=rangos_path,
    )
    a = agente.Agent(settings)
    a.sync.close()
    return a


def test_indicador_que_falla_no_impide_guardar(tmp_path) -> None:
    ruta = _escribir(tmp_path, {"corrales": [{"nombre": "A", "min_kg": 0, "max_kg": 900}]})
    a = _agente(tmp_path, ruta)
    try:
        a.hw = HardwareFijo("982000111111111", 312.5)
        a.indicador = IndicadorQueFalla()
        lectura = a.capture_once()
        assert lectura is not None
        assert lectura.weight_kg == 312.5  # el aparte no altera la lectura
        assert a.store.pending_count() == 1
    finally:
        a.store.close()


def test_el_indicador_ve_la_lectura_ya_guardada(tmp_path) -> None:
    ruta = _escribir(tmp_path, {"corrales": [{"nombre": "B", "min_kg": 250, "max_kg": 350}]})
    a = _agente(tmp_path, ruta)
    guardadas_al_indicar: list[int] = []

    class Espia:
        def mostrar(self, tag_id: str, peso_kg: float, corral: Corral | None) -> None:
            guardadas_al_indicar.append(a.store.pending_count())

    try:
        a.hw = HardwareFijo("982000111111111", 300.0)
        a.indicador = Espia()
        assert a.capture_once() is not None
        assert guardadas_al_indicar == [1]  # commit antes que indicador
    finally:
        a.store.close()


def test_sin_configuracion_captura_igual_y_no_indica(tmp_path) -> None:
    a = _agente(tmp_path)
    anotador = IndicadorAnotador()
    try:
        a.hw = HardwareFijo("982000111111111", 300.0)
        a.indicador = anotador
        assert a.capture_once() is not None
        assert anotador.vistos == []
        assert a.store.pending_count() == 1
    finally:
        a.store.close()
