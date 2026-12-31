"""Cola y confirmacion reales en Postgres, aisladas del proveedor externo."""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
from time import monotonic
from uuid import UUID, uuid4

import psycopg
import pytest
from fierro_api import dinero_notas_worker as worker
from fierro_api import main
from fierro_api.dinero_notas import proponer_movimientos
from fierro_api.dinero_notas_models import Extraction
from psycopg.rows import dict_row
from test_dinero import world as money_world  # noqa: F401 - fixture compartido

DSN = os.getenv('FIERRO_TEST_PG_DSN', '')
pytestmark = pytest.mark.skipif(not DSN, reason='FIERRO_TEST_PG_DSN no definido')


@pytest.fixture
def world(money_world, monkeypatch):  # noqa: F811 - inyeccion de fixture importado
    monkeypatch.setattr(main, 'settings', replace(main.settings, dinero_propuestas_enabled=True))
    yield money_world
    _, users, _ = money_world
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        cur.execute('DELETE FROM money_proposals WHERE source_entry_id IN '
                    '(SELECT entry_id FROM journal_entries WHERE author_id=ANY(%s))',
                    ([u.id for u in users],))
        cur.execute('DELETE FROM money_proposal_jobs WHERE entry_id IN '
                    '(SELECT entry_id FROM journal_entries WHERE author_id=ANY(%s))',
                    ([u.id for u in users],))


def note(client, *, body='Gaste $3000 en alimento para el hato.', **extra):
    data = {'entry_id': str(uuid4()), 'body': body, 'category': 'alimentacion',
            'occurred_at': '2026-11-15T12:00:00Z', **extra}
    response = client.post('/v1/journal', json=data)
    assert response.status_code == 200, response.text
    return data


def fake(*_):
    return Extraction(propuestas=[{'kind': 'gasto', 'category': 'alimento',
                                  'amount_mxn': '3000', 'evidencia_monto': '$3000',
                                  'scope': 'hato'}])


def process(extractor=fake):
    return worker.run_once(DSN, extractor, model='deterministic-test', version='test-v1')


def proposals(client, query=''):
    response = client.get('/v1/dinero/propuestas' + query)
    assert response.status_code == 200, response.text
    return response.json()['propuestas']


def job(entry_id):
    with psycopg.connect(DSN, row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute('SELECT * FROM money_proposal_jobs WHERE entry_id=%s', (entry_id,))
        return cur.fetchone()


def expire(entry_id):
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        cur.execute("UPDATE money_proposal_jobs SET available_at=now()-interval '1 second',"
                    "lease_until=now()-interval '1 second' WHERE entry_id=%s", (entry_id,))


def test_proposed_is_excluded_until_edited_confirmation(world):
    client, users, _ = world
    original = note(client)
    before = client.get('/v1/hato/dinero?mes=2026-11').json()['mes']
    assert process()
    draft = next(p for p in proposals(client) if p['source_entry_id'] == original['entry_id'])
    assert draft['nota_original'] == original['body'] and draft['status'] == 'propuesto'
    assert 'occurred_on' in draft['campos_supuestos']
    assert draft['model'] == 'deterministic-test'
    assert client.get('/v1/dinero/movimientos?estado=todos').json()['movements'] == []
    assert client.get('/v1/hato/dinero?mes=2026-11').json()['mes'] == before
    path = f"/v1/dinero/propuestas/{draft['proposal_id']}"
    confirmed = client.post(path + '/confirmar', json={'amount_mxn': '3250.50'})
    assert confirmed.status_code == 200, confirmed.text
    result = confirmed.json()
    money = result['confirmed_movement']
    assert money['amount_mxn'] == '3250.50'
    assert money['source_entry_id'] == original['entry_id'] and money['author_id'] == users[0].id
    assert result['data'] == draft['data']  # La sugerencia original queda para auditoria.
    assert client.post(path + '/confirmar', json={'amount_mxn': '3250.50'}).json() == result
    assert client.post(path + '/confirmar', json={}).status_code == 409
    assert client.post(path + '/descartar').status_code == 409
    assert len(client.get('/v1/dinero/movimientos').json()['movements']) == 1
    assert client.get('/v1/hato/dinero?mes=2026-11').json()['mes']['gastos_mxn'] == '3250.50'
    assert proposals(client) == []
    assert proposals(client, '?estado=confirmado')[0]['proposal_id'] == draft['proposal_id']
    assert not process()


def test_note_retry_and_both_journal_routes_enqueue_once(world):
    client, _, prefix = world
    original = note(client)
    assert client.post('/v1/journal', json=original).status_code == 200
    assert job(original['entry_id'])['attempts'] == 0
    assert process() and not process()
    data = {k: v for k, v in original.items() if k != 'animals'}
    data['entry_id'] = str(uuid4())
    assert client.post(f'/v1/animals/{prefix}a/journal', json=data).status_code == 200
    assert job(data['entry_id']) is not None
    note(client, body='Hoy llovio.', category='general')
    assert process(lambda *_: Extraction(propuestas=[])) and not process()
    assert len(proposals(client)) == 1


def test_slow_or_failing_model_does_not_block_or_lose_notes(world, caplog):
    client, _, _ = world
    first = note(client)
    started, release = Event(), Event()

    def slow(*_):
        started.set()
        assert release.wait(10)
        raise TimeoutError('TEXTO_PRIVADO_NO_LOGUEAR')

    with ThreadPoolExecutor(max_workers=1) as executor:
        task = executor.submit(process, slow)
        try:
            assert started.wait(5)
            begin = monotonic()
            second = note(client, body='La vaca esta sana.', category='general')
            assert monotonic() - begin < 1.5
            assert client.get('/v1/journal').json()['entries'][0]['entry_id'] in {
                first['entry_id'], second['entry_id'],
            }
        finally:
            release.set()
        assert task.result(timeout=5)
    assert job(first['entry_id'])['status'] == 'pending'
    assert job(first['entry_id'])['error_code'] == 'TimeoutError'
    assert 'TEXTO_PRIVADO_NO_LOGUEAR' not in caplog.text
    assert proposals(client) == []
    assert not process()  # Respeta backoff, no bucle infinito.
    for _ in range(2):
        expire(first['entry_id'])
        assert process(slow)
    assert job(first['entry_id'])['status'] == 'failed'
    assert job(first['entry_id'])['attempts'] == 3


def test_expired_worker_cannot_publish_or_fail_reclaimed_job(world):
    client, _, _ = world
    original = note(client)
    old = worker.claim(DSN)
    assert worker.claim(DSN) is None
    expire(original['entry_id'])
    new = worker.claim(DSN)
    assert old['lease_token'] != new['lease_token']
    drafts = proponer_movimientos(old['body'], old['tags'], old['reference_date'], extractor=fake)
    assert not worker.publish(DSN, old, drafts, model='old', version='old')
    worker.fail(DSN, old, ValueError('old'))
    assert job(original['entry_id'])['lease_token'] == new['lease_token']
    assert worker.publish(DSN, new, drafts, model='new', version='new')
    assert not worker.publish(DSN, new, drafts, model='new', version='new')
    assert len(proposals(client)) == 1


def test_last_crashed_attempt_eventually_fails(world):
    client, _, _ = world
    original = note(client)
    for _ in range(3):
        assert worker.claim(DSN)
        expire(original['entry_id'])
    assert worker.claim(DSN) is None
    assert job(original['entry_id'])['status'] == 'failed'


def test_org_isolation_server_source_and_discard_idempotence(world):
    client, users, _ = world
    original = note(client)
    assert process()
    draft = proposals(client, '?org=valle-verde')[0]  # Usuario normal sigue en su rancho.
    path = f"/v1/dinero/propuestas/{draft['proposal_id']}"
    for field in ('org_id', 'author_id', 'status', 'source_entry_id', 'movement_id'):
        response = client.post(path + '/confirmar', json={field: original['entry_id']})
        assert response.status_code == 422
    main.app.dependency_overrides[main.current_user] = lambda: users[1]
    assert proposals(client, '?org=los-encinos') == []
    assert client.post(path + '/confirmar', json={}).status_code == 404
    assert client.post(path + '/descartar').status_code == 404
    main.app.dependency_overrides[main.current_user] = lambda: users[0]
    discarded = client.post(path + '/descartar')
    assert discarded.status_code == 200
    assert client.post(path + '/descartar').json() == discarded.json()
    assert client.post(path + '/confirmar', json={}).status_code == 409
    assert client.get('/v1/dinero/movimientos?estado=todos').json()['movements'] == []
    main.app.dependency_overrides[main.current_user] = lambda: replace(users[0], is_superuser=True)
    assert client.get('/v1/dinero/propuestas').status_code == 400
    assert client.get('/v1/dinero/propuestas?org=los-encinos').status_code == 200
    assert client.post(path + '/descartar?org=org-inexistente').status_code == 422


@pytest.mark.parametrize('body,raw,edits', [
    ('Compre alimento para el hato.', {'scope': 'hato'}, {'amount_mxn': '500'}),
    ('Gaste $3000 en alimento.', {'scope': None, 'evidencia_monto': '$3000'}, {'scope': 'hato'}),
    ('Gaste $3000 en alimento para el hato, me dura un mes.',
     {'scope': 'hato', 'evidencia_monto': '$3000'},
     {'period_start': '2026-11-15', 'period_end': '2026-12-14'}),
])
def test_missing_amount_destination_or_period_requires_edit(world, body, raw, edits):
    client, _, _ = world
    note(client, body=body)
    assert process(lambda *_: Extraction(propuestas=[{'kind': 'gasto', 'category': 'alimento',
                                                      **raw}]))
    draft = proposals(client)[0]
    assert draft['pregunta'].count('?') == 1
    path = f"/v1/dinero/propuestas/{draft['proposal_id']}/confirmar"
    assert client.post(path, json={}).status_code == 422
    assert client.get('/v1/dinero/movimientos').json()['movements'] == []
    assert client.post(path, json=edits).status_code == 200


def test_atomic_confirmation_conflicts_and_concurrent_retries(world):
    from fierro_api.dinero_notas_models import ProposalConfirmIn
    from fierro_api.dinero_notas_store import confirmar

    client, users, prefix = world
    note(client)
    assert process()
    draft = proposals(client)[0]
    path = f"/v1/dinero/propuestas/{draft['proposal_id']}/confirmar"
    assert client.post(path, json={'scope': 'animales', 'animals': ['AJENO']}).status_code == 422
    assert proposals(client)[0]['status'] == 'propuesto'
    assert client.get('/v1/dinero/movimientos').json()['movements'] == []
    edits = ProposalConfirmIn(kind='compra', category=None, scope='animales',
                              animals=[prefix + 'a'])
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: confirmar(
            DSN, org=users[0].org_slug, proposal_id=UUID(draft['proposal_id']),
            author_id=users[0].id, edits=edits), range(2)))
    assert results[0] == results[1]
    note(client)
    assert process()
    second = proposals(client)[0]
    assert client.post(f"/v1/dinero/propuestas/{second['proposal_id']}/confirmar",
                       json=edits.model_dump(mode='json', exclude_unset=True)).status_code == 409
    assert proposals(client)[0]['status'] == 'propuesto'
    assert len(client.get('/v1/dinero/movimientos').json()['movements']) == 1


def test_pagination_and_bad_cursors(world):
    client, _, _ = world
    for _ in range(3):
        note(client)
        assert process()
    ids = []
    cursor = None
    for _ in range(3):
        response = client.get('/v1/dinero/propuestas', params={
            'limit': 1, **({'cursor': cursor} if cursor else {}),
        })
        assert response.status_code == 200, response.text
        data = response.json()
        ids.append(data['propuestas'][0]['proposal_id'])
        cursor = data['next_cursor']
    assert len(set(ids)) == 3 and cursor is None
    assert client.get('/v1/dinero/propuestas?cursor=basura').status_code == 400
    assert client.get('/v1/dinero/propuestas?limit=101').status_code == 422


def test_feature_disabled_does_not_enqueue(world, monkeypatch):
    client, _, _ = world
    monkeypatch.setattr(main, 'settings', replace(main.settings, dinero_propuestas_enabled=False))
    original = note(client)
    assert job(original['entry_id']) is None
    assert not process()


def test_changed_destination_resolves_missing_animal_and_sale_needs_no_weight(world):
    client, _, prefix = world
    note(client)
    assert process(lambda *_: Extraction(propuestas=[{
        'kind': 'gasto', 'category': 'alimento', 'evidencia_monto': '$3000',
        'scope': 'animales', 'animals': [],
    }]))
    draft = proposals(client)[0]
    assert 'animals' in draft['campos_pendientes']
    response = client.post(f"/v1/dinero/propuestas/{draft['proposal_id']}/confirmar",
                           json={'scope': 'hato'})
    assert response.status_code == 200, response.text
    note(client, body=f'Vendi {prefix}a en $17000.', animals=[prefix + 'a'])
    assert process(lambda *_: Extraction(propuestas=[{
        'kind': 'venta', 'category': None, 'scope': 'animales', 'animals': [prefix + 'a'],
        'evidencia_monto': '$17000', 'weight_kg': None,
    }]))
    draft = proposals(client)[0]
    response = client.post(f"/v1/dinero/propuestas/{draft['proposal_id']}/confirmar", json={})
    assert response.status_code == 200, response.text
    assert response.json()['confirmed_movement']['weight_kg'] is None


def test_two_expenses_remain_separate_and_can_resolve_independently(world):
    client, _, _ = world
    original = note(client, body='Para el hato gaste $3000 en alimento y $200 en vacunas.')
    assert process(lambda *_: Extraction(propuestas=[
        {'kind': 'gasto', 'category': 'alimento', 'evidencia_monto': '$3000', 'scope': 'hato'},
        {'kind': 'gasto', 'category': 'sanidad', 'evidencia_monto': '$200', 'scope': 'hato'},
    ]))
    drafts = proposals(client)
    assert len(drafts) == 2 and len({d['proposal_id'] for d in drafts}) == 2
    first, second = drafts
    assert client.post(f"/v1/dinero/propuestas/{first['proposal_id']}/confirmar",
                       json={}).status_code == 200
    discarded = client.post(f"/v1/dinero/propuestas/{second['proposal_id']}/descartar")
    assert discarded.status_code == 200
    rows = client.get('/v1/dinero/movimientos').json()['movements']
    assert len(rows) == 1 and rows[0]['source_entry_id'] == original['entry_id']
