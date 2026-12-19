"""Evaluación de #148 en CI: Postgres real y un cliente falso en lugar de Claude.

El cliente falso busca con los argumentos de `diario.json` y cita la primera
entrada que devuelve la herramienta (o dice "No encontré registros de" si no hay).
Así CI comprueba la mitad que no depende del modelo: que buscar_diario encuentra
la entrada esperada y que la validación de citas protege a cada organización.
La corrida con el modelo real es `python apps/api/tests/evals/diario_eval.py`.
"""

import json
import os
from types import SimpleNamespace

import diario_eval
import pytest
from fierro_api import asistente

DSN = os.getenv("FIERRO_TEST_PG_DSN", "")
pytestmark = pytest.mark.skipif(not DSN, reason="FIERRO_TEST_PG_DSN no definido")


class ClienteFalso:
    """Busca con argumentos fijos y cita la primera entrada encontrada."""

    def __init__(self, busqueda, cita_extra=None):
        self.busqueda, self.cita_extra = busqueda, cita_extra
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **kwargs):
        ultimo = kwargs["messages"][-1]["content"]
        if isinstance(ultimo, str):
            args = {"texto": None, "tag_id": None, "desde": None, "hasta": None,
                    **self.busqueda}
            uso = SimpleNamespace(type="tool_use", id="t1", name="buscar_diario", input=args)
            return SimpleNamespace(stop_reason="tool_use", content=[uso])
        entradas = json.loads(ultimo[0]["content"]).get("entradas", [])
        if entradas:
            texto = f"{entradas[0]['texto']} [entrada:{entradas[0]['entry_id']}]"
        else:
            texto = "No encontré registros de eso en el diario."
        if self.cita_extra:
            texto += f" También [entrada:{self.cita_extra}]."
        return SimpleNamespace(
            stop_reason="end_turn", content=[SimpleNamespace(type="text", text=texto)]
        )


@pytest.fixture
def ranchos():
    propio, otro = diario_eval.sembrar(DSN), diario_eval.sembrar(DSN)
    try:
        yield propio, otro
    finally:
        diario_eval.borrar(DSN, propio.org)
        diario_eval.borrar(DSN, otro.org)


def test_las_15_preguntas_encuentran_su_entrada(ranchos):
    rancho, _ = ranchos
    filas = []
    for caso in diario_eval.EVAL["preguntas"]:
        resultado = asistente.responder(
            ClienteFalso(caso["busqueda"]), pregunta=caso["pregunta"], previos=[],
            cargar=lambda: diario_eval.DatosDiario(DSN, rancho.org),
        )
        filas.append(diario_eval.calificar(caso, resultado, rancho))
    assert len(filas) == 15
    assert [f["pregunta"] for f in filas if not f["correcta"]] == []


def test_cita_a_otra_organizacion_se_quita(ranchos):
    rancho, otro = ranchos
    ajena = otro.ids["cojera-pinta"]
    resultado = asistente.responder(
        ClienteFalso({"texto": "cojera"}, cita_extra=ajena), pregunta="¿Cojera?",
        previos=[], cargar=lambda: diario_eval.DatosDiario(DSN, rancho.org),
    )
    assert ajena not in resultado["respuesta"]
    assert [c["entry_id"] for c in resultado["citas"]] == [rancho.ids["cojera-pinta"]]


def test_hasta_incluye_el_dia_completo(ranchos):
    from datetime import date

    rancho, _ = ranchos
    datos = diario_eval.DatosDiario(DSN, rancho.org)
    dia = datos.diario(texto=None, tag_id=None, desde=date(2026, 11, 1),
                       hasta=date(2026, 11, 1))
    assert [e["entry_id"] for e in dia] == [rancho.ids["cojera-pinta"]]
    assert len(datos.diario(texto=None, tag_id="colorada", desde=None, hasta=None)) == 7
