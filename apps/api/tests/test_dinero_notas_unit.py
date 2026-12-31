"""Fixtures locales verifican el procesamiento, nunca se presentan como calidad del modelo."""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fierro_api.dinero_notas import menciona_dinero, normalizar_monto, proponer_movimientos
from fierro_api.dinero_notas_models import Extraction
from pydantic import ValidationError

FIXTURES = [json.loads(line) for line in
            (Path(__file__).parent / 'fixtures/notas_dinero.jsonl')
            .read_text(encoding='utf-8').splitlines()]


@pytest.mark.parametrize('case', FIXTURES, ids=lambda c: c['id'])
def test_fixture_processing(case):
    result = proponer_movimientos(case['nota'], case['animales_mencionados'],
                                  date.fromisoformat(case['hoy']),
                                  extractor=lambda *_: Extraction(**case['model_response']))
    assert len(result) == len(case['expected'])
    for actual, expected in zip(result, case['expected'], strict=True):
        for key, value in expected.items():
            observed = getattr(actual, key)
            if key == 'pregunta':
                assert bool(observed) == value
                assert observed.count('?') == 1
            elif key in ('amount_mxn', 'weight_kg'):
                assert observed == (Decimal(value) if value is not None else None)
            elif key in ('occurred_on', 'period_start', 'period_end'):
                assert observed == (date.fromisoformat(value) if value else None)
            else:
                assert observed == value
    if case['expected']:
        assert menciona_dinero(case['nota'], case['category'])


@pytest.mark.parametrize('text,expected', [
    ('3 mil', '3000'), ('$3,000', '3000'), ('tres mil pesos', '3000'),
    ('$1,234.56', '1234.56'), ('dos mil quinientos treinta y un pesos', '2531'),
    ('quince pesos con cincuenta centavos', '15.50'), ('ciento veinte', '120'),
    ('$9999999999.99', '9999999999.99'), ('mil', '1000'), ('2.5 mil', '2500'),
    ('3,00', None), ('3.000,00', None), ('3.001', None), ('lo de siempre', None),
    ('-3000', None), ('0', None), ('NaN', None), ('40 kg', None),
    ('tres mil o cuatro mil', None), ('99999999999', None),
])
def test_exact_money_normalization(text, expected):
    assert normalizar_monto(text) == (Decimal(expected) if expected is not None else None)


def test_model_cannot_invent_amount_animals_or_destination():
    raw = {'propuestas': [{'kind': 'gasto', 'category': 'sanidad', 'amount_mxn': '400',
                          'evidencia_monto': '$400', 'scope': 'hato', 'animals': ['AJENO']}]}
    result = proponer_movimientos('Pague las vacunas.', [], date(2026, 11, 15),
                                  extractor=lambda *_: Extraction(**raw))[0]
    assert result.amount_mxn is None
    assert result.animals == [] and result.scope is None
    assert set(result.campos_supuestos) == {'occurred_on', 'animals', 'scope'}
    assert set(result.campos_pendientes) == {'amount_mxn', 'scope'}
    assert result.pregunta == '¿Cuál fue el monto en pesos?'


def test_weight_is_not_a_cost_and_model_extra_fields_are_forbidden():
    raw = {'propuestas': [{'kind': 'gasto', 'category': 'alimento', 'amount_mxn': '40',
                          'evidencia_monto': '40', 'scope': 'hato'}]}
    result = proponer_movimientos('40 kg de alimento para el hato.', [], date.today(),
                                  extractor=lambda *_: Extraction(**raw))[0]
    assert result.amount_mxn is None
    for field in ('source_entry_id', 'org_id', 'status', 'author_id'):
        with pytest.raises(ValidationError):
            Extraction(propuestas=[{**raw['propuestas'][0], field: 'inventado'}])
    with pytest.raises(ValidationError):
        Extraction(propuestas=[{'pregunta': '¿Cuanto? ¿Para quien?'}])


def test_fixture_set_has_required_coverage():
    assert len(FIXTURES) == 25
    assert sum(not c['expected'] for c in FIXTURES) >= 5
    assert any(len(c['expected']) == 2 for c in FIXTURES)
    assert any(c['id'] == '06-venta-sin-peso' for c in FIXTURES)
    assert any(c['id'] == '07-lo-de-siempre' for c in FIXTURES)


def test_provider_uses_structured_output_timeout_no_retries_and_rejects_incomplete(monkeypatch):
    from types import SimpleNamespace

    import anthropic
    from fierro_api.dinero_notas import AnthropicExtractor

    captured = {}
    response = SimpleNamespace(stop_reason='end_turn', model='test-model',
                               parsed_output=Extraction(propuestas=[]))

    def parse(**kwargs):
        captured.update(kwargs)
        return response

    def client(**kwargs):
        assert kwargs['timeout'] == 15 and kwargs['max_retries'] == 0
        return SimpleNamespace(messages=SimpleNamespace(parse=parse))

    monkeypatch.setattr(anthropic, 'Anthropic', client)
    extractor = AnthropicExtractor('test-only')
    assert extractor('nota', ['A'], date(2026, 11, 15)) == Extraction(propuestas=[])
    assert captured['output_format'] is Extraction
    assert json.loads(captured['messages'][0]['content']) == {
        'nota': 'nota', 'animales_mencionados': ['A'], 'fecha_referencia': '2026-11-15',
    }
    for stop, parsed in [('max_tokens', Extraction(propuestas=[])), ('refusal', None),
                         ('end_turn', None)]:
        response.stop_reason, response.parsed_output = stop, parsed
        with pytest.raises(ValueError, match='incompleta'):
            extractor('nota', [], date.today())


@pytest.mark.parametrize('nota,evidence', [
    ('Pague 200 o 300 pesos para el hato.', '300 pesos'),
    ('Pague $50 por kg para el hato.', '$50'),
    ('Pague 3 mil para el hato.', '3'),
    ('Pague $3000 para el hato.', '300'),
])
def test_ambiguous_unit_prices_and_partial_quotes_cannot_be_total(nota, evidence):
    result = proponer_movimientos(nota, [], date.today(), extractor=lambda *_: Extraction(
        propuestas=[{'kind': 'gasto', 'category': 'alimento', 'scope': 'hato',
                     'amount_mxn': '3000', 'evidencia_monto': evidence}],
    ))[0]
    assert result.amount_mxn is None
    assert result.pregunta == '¿Cuál fue el monto en pesos?'


def test_evaluation_cli_local_report_and_missing_real_key(tmp_path):
    import os
    import subprocess
    import sys

    script = Path(__file__).resolve().parents[3] / 'scripts/evaluar_notas_dinero.py'
    report = tmp_path / 'evaluacion.md'
    result = subprocess.run([sys.executable, str(script), '--output', str(report)],
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    assert 'NO MIDE CALIDAD DEL MODELO' in report.read_text(encoding='utf-8')
    detail = json.loads(report.with_suffix('.json').read_text(encoding='utf-8'))
    assert detail['real'] is False and len(detail['rows']) == 25
    assert all(row['correct'] for row in detail['rows'])
    env = {k: v for k, v in os.environ.items() if k != 'ANTHROPIC_API_KEY'}
    real_report = tmp_path / 'real.md'
    result = subprocess.run([sys.executable, str(script), '--real', '--output', str(real_report)],
                            env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == 2 and 'Falta ANTHROPIC_API_KEY' in result.stderr
    assert not real_report.exists()
