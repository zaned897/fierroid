"""Cola durable de propuestas. Ninguna llamada al modelo ocurre al guardar notas."""
from __future__ import annotations

import argparse
import logging
import random
import time
from typing import Any
from uuid import UUID, uuid4, uuid5

from fierro_api.db import require_row
from fierro_api.dinero_notas import (
    PROMPT_VERSION,
    AnthropicExtractor,
    Extractor,
    menciona_dinero,
    proponer_movimientos,
)
from fierro_api.dinero_notas_models import ExtractedProposal, ProposalData

logger = logging.getLogger(__name__)


def enqueue(cur: Any, entry_id: UUID, org_id: int, body: str, category: str) -> None:
    if menciona_dinero(body, category):
        cur.execute('INSERT INTO money_proposal_jobs(entry_id,org_id) VALUES (%s,%s) '
                    'ON CONFLICT (entry_id) DO NOTHING', (entry_id, org_id))


def claim(dsn: str) -> dict[str, Any] | None:
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        # Un tercer intento interrumpido tambien termina: no queda running para siempre.
        cur.execute("UPDATE money_proposal_jobs SET status='failed',error_code='LeaseExpired',"
                    "lease_token=NULL,lease_until=NULL WHERE status='running' "
                    'AND lease_until<now() AND attempts=3')
        cur.execute("WITH candidate AS (SELECT entry_id FROM money_proposal_jobs "
                    "WHERE attempts<3 AND ((status='pending' AND available_at<=now()) "
                    "OR (status='running' AND lease_until<now())) "
                    'ORDER BY available_at,created_at,entry_id FOR UPDATE SKIP LOCKED LIMIT 1) '
                    "UPDATE money_proposal_jobs j SET status='running',attempts=j.attempts+1,"
                    "lease_token=%s,lease_until=now()+interval '90 seconds',error_code=NULL "
                    'FROM candidate c WHERE j.entry_id=c.entry_id RETURNING j.*', (uuid4(),))
        job = cur.fetchone()
        if job is None:
            return None
        cur.execute("SELECT e.body,(e.occurred_at AT TIME ZONE 'UTC')::date AS reference_date, "
                    'COALESCE(array_agg(a.tag_id ORDER BY a.tag_id) '
                    "FILTER (WHERE a.id IS NOT NULL),'{}') AS tags "
                    'FROM journal_entries e LEFT JOIN journal_entry_animals ea '
                    'ON ea.entry_id=e.entry_id AND ea.org_id=e.org_id '
                    'LEFT JOIN animals a ON a.id=ea.animal_id AND a.org_id=e.org_id '
                    'WHERE e.entry_id=%s AND e.org_id=%s GROUP BY e.entry_id',
                    (job['entry_id'], job['org_id']))
        return {**job, **require_row(cur.fetchone(), 'nota de la cola')}


def publish(dsn: str, job: dict[str, Any], proposals: list[ExtractedProposal],
            *, model: str, version: str) -> bool:
    import psycopg
    from psycopg.types.json import Jsonb

    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT entry_id FROM money_proposal_jobs WHERE entry_id=%s "
                    "AND status='running' AND lease_token=%s FOR UPDATE",
                    (job['entry_id'], job['lease_token']))
        if cur.fetchone() is None:
            return False  # Otro proceso recupero el trabajo; el resultado viejo no se publica.
        for index, proposal in enumerate(proposals):
            data = ProposalData.model_validate(proposal.model_dump(
                exclude={'campos_supuestos', 'campos_pendientes', 'pregunta', 'evidencia_monto'},
            )).model_dump(mode='json')
            cur.execute('INSERT INTO money_proposals(proposal_id,org_id,source_entry_id,ordinal,'
                        'data,campos_supuestos,campos_pendientes,pregunta,model,model_version) '
                        'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) '
                        'ON CONFLICT (source_entry_id,ordinal) DO NOTHING',
                        (uuid5(job['entry_id'], f'money-proposal-{index}'), job['org_id'],
                         job['entry_id'], index, Jsonb(data), proposal.campos_supuestos,
                         proposal.campos_pendientes,
                         proposal.pregunta, model, version))
        cur.execute("UPDATE money_proposal_jobs SET status='done',lease_token=NULL,"
                    'lease_until=NULL WHERE entry_id=%s', (job['entry_id'],))
        return True


def fail(dsn: str, job: dict[str, Any], error: Exception) -> None:
    import psycopg

    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("UPDATE money_proposal_jobs SET status=CASE WHEN attempts=3 THEN 'failed' "
                    "ELSE 'pending' END,available_at=now()+(%s * interval '1 second'),"
                    "lease_token=NULL,lease_until=NULL,error_code=%s WHERE entry_id=%s "
                    "AND status='running' AND lease_token=%s",
                    (30 * 2 ** (job['attempts'] - 1) + random.uniform(0, 10), type(error).__name__,
                     job['entry_id'], job['lease_token']))
    # Ni texto de notas, ni respuesta, ni excepcion del proveedor (puede contener datos).
    logger.warning('Extraccion fallida entry_id=%s error=%s intento=%s',
                   job['entry_id'], type(error).__name__, job['attempts'])


def run_once(dsn: str, extractor: Extractor, *, model: str,
             version: str = PROMPT_VERSION) -> bool:
    job = claim(dsn)
    if job is None:
        return False
    try:
        proposals = proponer_movimientos(job['body'], job['tags'], job['reference_date'],
                                         extractor=extractor)
        publish(dsn, job, proposals, model=model, version=getattr(extractor, 'version', version))
    except Exception as exc:  # noqa: BLE001 - aislar una nota/proveedor; el trabajo queda durable
        fail(dsn, job, exc)
    return True


def main() -> None:
    from fierro_api.settings import Settings

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch', action='store_true', help='Revisar cola cada cinco segundos')
    parser.add_argument('--limit', type=int, default=25, help='Maximo de notas por tanda')
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error('--limit debe estar entre 1 y 100')
    settings = Settings.from_env()
    settings.validate()
    if not settings.dsn or not settings.dinero_propuestas_enabled or not settings.anthropic_api_key:
        parser.error('Requiere Postgres, FIERRO_DINERO_PROPUESTAS_ENABLED=1 y ANTHROPIC_API_KEY')
    extractor = AnthropicExtractor(settings.anthropic_api_key)
    logging.basicConfig(level=logging.INFO)
    while True:
        for _ in range(args.limit):
            if not run_once(settings.dsn, extractor, model=extractor.model):
                break
        if not args.watch:
            return
        time.sleep(5)


if __name__ == '__main__':
    main()
