"""Evalua 25 notas sinteticas. Solo --real llama a Anthropic; nunca se ejecuta en CI."""
from __future__ import annotations

import argparse
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path
from time import monotonic
from typing import Any

from fierro_api.asistente import MODELO
from fierro_api.dinero_notas import AnthropicExtractor, Extractor, proponer_movimientos
from fierro_api.dinero_notas_models import ExtractedProposal, Extraction

FIXTURES = Path(__file__).resolve().parents[1] / 'apps/api/tests/fixtures/notas_dinero.jsonl'


def signature(items: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Orden irrelevante; decimales exactos. No se redondea para aprobar una nota."""
    return sorted((str(p['kind']),
                   format(Decimal(str(p['amount_mxn'])).normalize(), 'f')
                   if p['amount_mxn'] is not None else 'null',
                   str(p['category'])) for p in items)


def matches(expected: list[dict[str, Any]], actual: list[ExtractedProposal]) -> bool:
    return signature(expected) == signature([p.model_dump(mode='json') for p in actual])


def evaluate(cases: list[dict[str, Any]], extractor: Extractor | None,
             *, expenses_only: bool = False) -> list[dict[str, Any]]:
    rows = []
    for case in cases:
        start = monotonic()
        actual: list[ExtractedProposal] = []
        error = None
        try:
            # El extractor real recibe solo nota, aretes y fecha, nunca respuestas esperadas.
            local_response = Extraction(**case['model_response'])
            chosen = extractor or (lambda *_, response=local_response: response)
            actual = proponer_movimientos(case['nota'], case['animales_mencionados'],
                                          date.fromisoformat(case['hoy']), extractor=chosen)
            if expenses_only:
                actual = [p for p in actual if p.kind == 'gasto']
        except Exception as exc:  # noqa: BLE001 - continuar evaluacion, sin volcar datos del proveedor
            error = type(exc).__name__
        expected = case['expected']
        if expenses_only:
            expected = [p for p in expected if p['kind'] == 'gasto']
        rows.append({'id': case['id'], 'expected': expected,
                     'actual': [p.model_dump(mode='json') for p in actual],
                     'correct': error is None and matches(expected, actual),
                     'error': error, 'seconds': round(monotonic() - start, 3)})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--real', action='store_true', help='25 llamadas externas, requiere clave')
    parser.add_argument('--model', default=MODELO)
    parser.add_argument('--solo-gastos', action='store_true',
                        help='Medir fallback de gastos solamente')
    parser.add_argument('--output', type=Path, help='Guardar tabla .md y detalle .json')
    args = parser.parse_args()
    extractor = None
    if args.real:
        key = os.getenv('ANTHROPIC_API_KEY', '').strip()
        if not key:
            parser.error('Falta ANTHROPIC_API_KEY; no se hicieron llamadas externas')
        extractor = AnthropicExtractor(key, model=args.model)
    cases = [json.loads(line) for line in FIXTURES.read_text(encoding='utf-8').splitlines()]
    rows = evaluate(cases, extractor, expenses_only=args.solo_gastos)
    correct = sum(row['correct'] for row in rows)
    mode = 'MODELO REAL' if args.real else 'LOCAL CON DOBLES: NO MIDE CALIDAD DEL MODELO'
    header = (f'# Evaluacion de notas de dinero\n\nModo: {mode}.\n\n'
              f'Alcance: {"solo gastos" if args.solo_gastos else "gastos, compras y ventas"}.\n\n'
              f'Resultado: {correct}/{len(rows)} notas ({correct / len(rows):.0%}).\n\n')
    if extractor:
        header += f'Modelo: {extractor.model}. Version: {extractor.version}.\n\n'
    else:
        header += ('El umbral real de >=80% sigue pendiente; '
                   'este resultado no habilita el producto.\n\n')
    table = '| Nota | Tipo/monto/categoria | Error | Segundos |\n|---|---|---|---|\n'
    table += ''.join(f'| {r["id"]} | {"OK" if r["correct"] else "FALLO"} | '
                     f'{r["error"] or "—"} | {r["seconds"]} |\n' for r in rows)
    report = header + table
    print(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding='utf-8')
        args.output.with_suffix('.json').write_text(json.dumps(
            {'mode': mode, 'real': args.real, 'expenses_only': args.solo_gastos, 'rows': rows},
            ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 0 if (correct / len(rows) >= 0.8 if args.real else correct == len(rows)) else 1


if __name__ == '__main__':
    raise SystemExit(main())
