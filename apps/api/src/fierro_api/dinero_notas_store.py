"""Borradores y resolucion atomica; reutiliza las reglas del ledger."""
from datetime import datetime
from typing import Any
from uuid import UUID, uuid5

from fierro_api import dinero_store as money
from fierro_api.animals import _org_id
from fierro_api.db import require_row
from fierro_api.dinero_models import MovementIn
from fierro_api.dinero_notas_models import ProposalConfirmIn

SELECT = ('SELECT p.*, o.slug AS org, e.body AS nota_original FROM money_proposals p '
          'JOIN organizations o ON o.id=p.org_id '
          'JOIN journal_entries e ON e.entry_id=p.source_entry_id AND e.org_id=p.org_id ')


def _public(cur: Any, row: dict[str, Any]) -> dict[str, Any]:
    public = {k: v for k, v in row.items() if k not in ('org_id', 'confirmation_edits', 'ordinal')}
    public['confirmed_movement'] = None
    if row['confirmed_movement_id']:
        public['confirmed_movement'] = money._public(require_row(
            money._find(cur, row['confirmed_movement_id']), 'movimiento confirmado',
        ))
    return public


def listar(dsn: str, *, org: str, estado: str, limit: int,
           before: tuple[datetime, UUID] | None = None) -> list[dict[str, Any]]:
    import psycopg
    from psycopg.rows import dict_row

    query = SELECT + 'WHERE o.slug=%s'
    params: list[Any] = [org]
    if estado != 'todos':
        query += ' AND p.status=%s'
        params.append(estado)
    if before:
        query += ' AND (p.created_at,p.proposal_id)<(%s,%s)'
        params.extend(before)
    query += ' ORDER BY p.created_at DESC,p.proposal_id DESC LIMIT %s'
    params.append(limit)
    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()
        return [_public(cur, row) for row in rows]


def _locked(cur: Any, org: str, proposal_id: UUID) -> dict[str, Any]:
    org_id = _org_id(cur, org)
    cur.execute('SELECT proposal_id FROM money_proposals '
                'WHERE proposal_id=%s AND org_id=%s FOR UPDATE', (proposal_id, org_id))
    if cur.fetchone() is None:
        raise money.MovementMissing('No se encontro la propuesta')
    cur.execute(SELECT + 'WHERE p.proposal_id=%s AND p.org_id=%s', (proposal_id, org_id))
    return dict(require_row(cur.fetchone(), 'propuesta bloqueada'))


def confirmar(dsn: str, *, org: str, proposal_id: UUID, author_id: int,
              edits: ProposalConfirmIn) -> dict[str, Any]:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb

    changes = edits.model_dump(mode='json', exclude_unset=True)
    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        row = _locked(cur, org, proposal_id)
        if row['status'] == 'confirmado':
            if changes != row['confirmation_edits']:
                raise money.MovementConflict('La propuesta ya se confirmo con otros cambios')
            return _public(cur, row)
        if row['status'] == 'descartado':
            raise money.MovementConflict('La propuesta ya fue descartada')
        movement = MovementIn.model_validate({
            **row['data'], **changes,
            'movement_id': uuid5(proposal_id, 'confirmed-money'),
            'source_entry_id': row['source_entry_id'],
        })
        # MovementIn ya valida monto, categoria y destino segun las ediciones.
        # Un periodo expresamente ambiguo tampoco puede desaparecer al confirmar.
        if movement.kind == 'gasto' and set(row['campos_pendientes']) & {
            'period_start', 'period_end',
        } and (movement.period_start is None or movement.period_end is None):
            raise ValueError('Falta aclarar el periodo antes de confirmar')
        confirmed = money.add_in_transaction(cur, org_id=row['org_id'], author_id=author_id,
                                            movement=movement)
        cur.execute("UPDATE money_proposals SET status='confirmado',confirmed_movement_id=%s,"
                    'confirmation_edits=%s,resolved_by=%s,resolved_at=now() '
                    'WHERE proposal_id=%s',
                    (confirmed['movement_id'], Jsonb(changes), author_id, proposal_id))
        cur.execute(SELECT + 'WHERE p.proposal_id=%s', (proposal_id,))
        return _public(cur, require_row(cur.fetchone(), 'propuesta confirmada'))


def descartar(dsn: str, *, org: str, proposal_id: UUID, author_id: int) -> dict[str, Any]:
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        row = _locked(cur, org, proposal_id)
        if row['status'] == 'confirmado':
            raise money.MovementConflict('La propuesta ya fue confirmada')
        if row['status'] != 'descartado':
            cur.execute("UPDATE money_proposals SET status='descartado',resolved_by=%s,"
                        'resolved_at=now() WHERE proposal_id=%s', (author_id, proposal_id))
            cur.execute(SELECT + 'WHERE p.proposal_id=%s', (proposal_id,))
            row = require_row(cur.fetchone(), 'propuesta descartada')
        return _public(cur, row)
