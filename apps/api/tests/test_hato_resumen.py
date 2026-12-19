"""Resumen completo: aislamiento, calidad del peso y fecha de captura."""
import os
from dataclasses import replace
from uuid import uuid4

import pytest
from fierro_api.hato import puntos_tendencia, resumen_panel

DSN = os.getenv("FIERRO_TEST_PG_DSN", "")


def reading(i, kg=400, **extra):
    return {"event_id": str(i), "tag_id": "A", "device_id": "bascula",
            "captured_at": f"2026-01-{i:02}T12:00:00+00:00", "weight_kg": kg,
            "stable": True, "source": "serial", **extra}


def test_no_inventa_pesos_ni_cambia_reglas_existentes():
    rows = [reading(1), reading(2, None), reading(3, 500, stable=False),
            reading(4, 410, source="mock"), reading(5, float("nan")),
            reading(6, -1), reading(7, 415, source="proto-rc522"),
            reading(8, 420, source="synthetic"), reading(9, tag_id="B", kg=None)]
    result = resumen_panel(rows)
    assert result["animales_con_lecturas"] == 2
    assert result["lecturas"] == 6
    assert all(a["variacion_kg"] is None for a in result["animales"])
    assert result["ultima_captura"]["weight_kg"] is None
    assert [p["event_id"] for p in puntos_tendencia(rows)] == ["1"]
    included = resumen_panel(rows, incluir_pruebas=True)
    assert included["lecturas"] == 9
    assert included["animales"][0]["variacion_kg"] == 5
    assert resumen_panel([])["ultima_captura"] is None
    assert resumen_panel([])["animales"] == []


@pytest.fixture
def world(monkeypatch):
    if not DSN:
        pytest.skip("FIERRO_TEST_PG_DSN no definido")
    import psycopg
    from fastapi.testclient import TestClient
    from fierro_api import main
    from fierro_api.auth import AuthUser, create_user
    from fierro_api.migrate import apply_migrations
    from fierro_api.store import build_store

    apply_migrations(DSN)
    prefix = "resumen-" + uuid4().hex[:10]
    orgs = [prefix + "a", prefix + "b"]
    devices, org_ids, users = [], [], []
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        # Solo la base desechable de pruebas: legado con peso nulo, restaurado al salir.
        cur.execute("ALTER TABLE readings ALTER COLUMN weight_kg DROP NOT NULL")
        for org in orgs:
            cur.execute("INSERT INTO organizations(slug,name) VALUES (%s,%s) RETURNING id",
                        (org, org))
            org_id = cur.fetchone()[0]
            org_ids.append(org_id)
            cur.execute("INSERT INTO ranches(org_id,slug,name) VALUES (%s,'uno','Uno') "
                        "RETURNING id",
                        (org_id,))
            device = org + "-device"
            devices.append(device)
            cur.execute("INSERT INTO devices(device_id,ranch_id) VALUES (%s,%s)",
                        (device, cur.fetchone()[0]))
    for org, org_id in zip(orgs, org_ids, strict=True):
        user_id = create_user(DSN, email=org + "@example.test", org_slug=org)
        users.append(AuthUser(user_id, org + "@example.test", org_id, org, False))
    store = build_store(dsn=DSN, db_path="")
    monkeypatch.setattr(main, "settings", replace(main.settings, dsn=DSN))
    monkeypatch.setattr(main, "store", store)
    main.app.dependency_overrides[main.current_user] = lambda: users[0]
    try:
        with TestClient(main.app) as client:
            yield client, users, devices, main
    finally:
        main.app.dependency_overrides.pop(main.current_user, None)
        store.close()
        with psycopg.connect(DSN) as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM readings WHERE device_id=ANY(%s)", (devices,))
            cur.execute("ALTER TABLE readings ALTER COLUMN weight_kg SET NOT NULL")
            cur.execute("DELETE FROM devices WHERE device_id=ANY(%s)", (devices,))
            cur.execute("DELETE FROM users WHERE org_id=ANY(%s)", (org_ids,))
            cur.execute("DELETE FROM ranches WHERE org_id=ANY(%s)", (org_ids,))
            cur.execute("DELETE FROM organizations WHERE id=ANY(%s)", (org_ids,))


def insert(device, rows):
    import psycopg
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        cur.executemany("""INSERT INTO readings(event_id,device_id,tag_id,weight_kg,captured_at,
                           stable,source) VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                        [(device + r["event_id"], device, r["tag_id"], r["weight_kg"],
                          r["captured_at"], r["stable"], r["source"]) for r in rows])


def test_todas_las_lecturas_aislamiento_y_sincronizacion_tardia(world):
    client, users, devices, main = world
    insert(devices[0], [reading(1, 400), reading(2, 410), reading(3, None),
                        reading(4, 900, stable=False), reading(5, 999, source="mock"),
                        reading(6, 999, source="synthetic"), reading(7, 999, source="proto-rfid")])
    insert(devices[1], [reading(1, 900), reading(2, 800)])  # Mismo arete, otra org.
    # Se sincroniza despues, pero su fecha es anterior al ultimo pesaje.
    insert(devices[0], [reading(0, 395, captured_at="2025-12-31T12:00:00+00:00")])
    params = {"org": users[1].org_slug, "limit": 1}
    body = client.get("/v1/hato/resumen", params=params).json()
    assert body["org"] == users[0].org_slug
    assert body["lecturas"] == 5
    assert body["animales_con_lecturas"] == 1
    assert body["ultima_captura"]["event_id"] == devices[0] + "4"
    assert body["animales"][0]["variacion_kg"] == 10
    assert body == client.get("/v1/hato/resumen", params={**params, "limit": 500}).json() | {
        "corte": body["corte"]}
    included = client.get("/v1/hato/resumen?incluir_pruebas=true").json()
    assert included["lecturas"] == 8
    assert included["animales"][0]["ultimo"]["weight_kg"] == 999
    assert included["incluye_pruebas"] is True
    main.app.dependency_overrides[main.current_user] = lambda: users[1]
    assert client.get("/v1/hato/resumen").json()["animales"][0]["variacion_kg"] == -100


def test_periodo_vacio_validacion_y_superusuario(world):
    client, users, devices, main = world
    assert client.get("/v1/hato/resumen").json()["ultima_captura"] is None
    insert(devices[0], [reading(1), reading(2, 410)])
    body = client.get("/v1/hato/resumen", params={"desde": "2026-01-02T00:00:00Z"}).json()
    assert body["animales"][0]["variacion_kg"] is None
    assert client.get("/v1/hato/resumen?desde=ayer").status_code == 422
    assert client.get("/v1/hato/resumen?desde=2026-01-02").status_code == 422
    assert client.get("/v1/hato/resumen?desde=2026-02-01T00:00:00Z&hasta=2026-01-01T00:00:00Z"
                      ).status_code == 422
    main.app.dependency_overrides[main.current_user] = lambda: replace(users[0], is_superuser=True)
    assert client.get("/v1/hato/resumen").status_code == 400
    assert client.get("/v1/hato/resumen?org=inexistente").status_code == 404
    other = client.get("/v1/hato/resumen", params={"org": users[1].org_slug}).json()
    assert other["animales"] == []


def test_resumen_no_usa_el_tope_del_listado(world):
    client, _, devices, _ = world
    insert(devices[0], [reading(i, tag_id=f"animal-{i}",
                               captured_at="2026-01-01T12:00:00Z") for i in range(1, 151)])
    assert len(client.get("/v1/readings?limit=5").json()["readings"]) == 5
    body = client.get("/v1/hato/resumen?limit=5").json()
    assert body["animales_con_lecturas"] == 150
    assert body["lecturas"] == 150
    assert all(a["variacion_kg"] is None for a in body["animales"])
