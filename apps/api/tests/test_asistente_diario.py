"""El asistente con el diario del rancho (#148), sin red ni base de datos."""

import json
import logging
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from fierro_api import asistente

E1 = "11111111-1111-4111-8111-111111111111"
E2 = "22222222-2222-4222-8222-222222222222"
AJENA = "99999999-9999-4999-8999-999999999999"


class FakeClient:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return next(self.responses)


def uso(entrada=0, salida=0):
    return SimpleNamespace(input_tokens=entrada, output_tokens=salida)


def tool(name, *, tool_id="t1", usage=None, **arguments):
    return SimpleNamespace(
        stop_reason="tool_use", usage=usage,
        content=[SimpleNamespace(type="tool_use", id=tool_id, name=name, input=arguments)],
    )


def text(texto, usage=None):
    return SimpleNamespace(
        stop_reason="end_turn", usage=usage, content=[SimpleNamespace(type="text", text=texto)]
    )


def entrada(entry_id, body="Cojera en la pata trasera de La Pinta.", animals=("pinta",)):
    return {
        "entry_id": entry_id, "occurred_at": "2026-11-01T08:00:00+00:00",
        "created_at": "2026-11-01T08:00:00+00:00", "category": "salud", "body": body,
        "author": "Ana", "animals": list(animals),
    }


def datos(diario=(), bitacora=()):
    return SimpleNamespace(
        lecturas=[], fichas=[{"tag_id": "pinta", "alias": "La Pinta"}], truncado=False,
        bitacora=Mock(return_value=list(bitacora)), dinero=Mock(return_value=None),
        diario=Mock(return_value=list(diario)),
    )


def buscar(**kw):
    return tool("buscar_diario", **{"texto": None, "tag_id": None, "desde": None,
                                    "hasta": None, **kw})


def test_buscar_diario_pasa_filtros_y_recorta_entradas():
    largas = [entrada(f"{i:08d}-0000-4000-8000-000000000000", body="x" * 900)
              for i in range(20)]
    d = datos(diario=largas)
    client = FakeClient(
        buscar(texto="  vacuna ", tag_id="pinta", desde="2026-11-01", hasta="2026-11-30"),
        text("Listo."),
    )
    result = asistente.responder(client, pregunta="¿Vacunas?", previos=[], cargar=lambda: d)
    d.diario.assert_called_once_with(
        texto="vacuna", tag_id="pinta", desde=date(2026, 11, 1), hasta=date(2026, 11, 30)
    )
    enviado = json.loads(client.calls[1]["messages"][-1]["content"][0]["content"])
    assert len(enviado["entradas"]) == asistente.MAX_ENTRADAS_DIARIO
    assert len(enviado["entradas"][0]["texto"]) == asistente.MAX_CUERPO_DIARIO
    assert "author" not in enviado["entradas"][0]
    assert result["consultas"][0]["entradas_diario"] == asistente.MAX_ENTRADAS_DIARIO


def test_buscar_diario_sin_texto_ni_fechas_usa_nulls():
    d = datos()
    client = FakeClient(buscar(), text("No encontré registros de lluvia."))
    asistente.responder(client, pregunta="¿Llovió?", previos=[], cargar=lambda: d)
    d.diario.assert_called_once_with(texto=None, tag_id=None, desde=None, hasta=None)


def test_fecha_mal_escrita_es_error_sin_consultar():
    d = datos()
    client = FakeClient(buscar(desde="ayer"), text("No encontré registros de eso."))
    asistente.responder(client, pregunta="¿Ayer?", previos=[], cargar=lambda: d)
    d.diario.assert_not_called()
    assert client.calls[1]["messages"][-1]["content"][0]["is_error"] is True


def test_cita_valida_se_conserva_y_se_devuelve():
    d = datos(diario=[entrada(E1)])
    client = FakeClient(
        buscar(texto="cojera"), text(f"La Pinta tuvo cojera en la pata trasera [entrada:{E1}].")
    )
    result = asistente.responder(client, pregunta="¿Pinta?", previos=[], cargar=lambda: d)
    assert f"[entrada:{E1}]" in result["respuesta"]
    assert [c["entry_id"] for c in result["citas"]] == [E1]
    assert result["citas"][0]["fecha"] == "2026-11-01T08:00:00+00:00"


def test_cita_inventada_o_ajena_se_quita_y_se_registra(caplog):
    d = datos(diario=[entrada(E1)])
    client = FakeClient(
        buscar(texto="cojera"),
        text(f"Cojera [entrada:{E1}]. Vacuna [entrada:{AJENA}]. Otra [entrada:inventada]."),
    )
    with caplog.at_level(logging.WARNING, logger="fierro_api.asistente"):
        result = asistente.responder(client, pregunta="¿Pinta?", previos=[], cargar=lambda: d)
    assert AJENA not in result["respuesta"]
    assert "inventada" not in result["respuesta"]
    assert result["respuesta"] == f"Cojera [entrada:{E1}]. Vacuna. Otra."
    assert [c["entry_id"] for c in result["citas"]] == [E1]
    assert "se quitaron 2 citas" in caplog.text
    assert AJENA in caplog.text


def test_cita_sin_herramientas_no_vale():
    client = FakeClient(text(f"La Pinta cojea [entrada:{E1}]."))
    result = asistente.responder(client, pregunta="¿Pinta?", previos=[], cargar=Mock())
    assert result["citas"] == []
    assert "[entrada:" not in result["respuesta"]


def test_ficha_animal_trae_entry_id_y_permite_citar():
    d = datos(bitacora=[entrada(E2, body="Apetito normal.")])
    client = FakeClient(
        tool("ficha_animal", tag_id="pinta"), text(f"Come bien [entrada:{E2}].")
    )
    result = asistente.responder(client, pregunta="¿Pinta?", previos=[], cargar=lambda: d)
    ficha = json.loads(client.calls[1]["messages"][-1]["content"][0]["content"])
    assert ficha["bitacora"][0]["entry_id"] == E2
    assert [c["entry_id"] for c in result["citas"]] == [E2]


def test_salud_del_hato_es_del_tema_y_no_se_diagnostica():
    # La regla de fuera de tema ya no lista clima ni salud del hato; el diario sí entra.
    reglas = asistente.SISTEMA
    fuera = reglas.split("Si la pregunta")[1].split("no llames")[0]
    assert "clima" not in fuera and "salud humana" in fuera
    assert "salud, vacunas" in reglas
    assert "Nunca diagnostiques" in reglas
    assert "No encontré registros de" in reglas
    assert "[entrada:<entry_id>]" in reglas
    assert any(h["name"] == "buscar_diario" for h in asistente.HERRAMIENTAS)


def test_costo_por_pregunta_queda_en_el_log(caplog):
    d = datos(diario=[entrada(E1)])
    client = FakeClient(
        buscar(texto="cojera", usage=uso(1000, 100)),
        text(f"Cojera [entrada:{E1}].", usage=uso(2000, 50)),
    )
    with caplog.at_level(logging.INFO, logger="fierro_api.asistente"):
        asistente.responder(client, pregunta="¿Pinta?", previos=[], cargar=lambda: d)
    assert "tokens_entrada=3000 tokens_salida=150" in caplog.text
    assert "costo_usd=0.000375" in caplog.text
