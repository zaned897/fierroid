"""SMTP simulado; Postgres real para preferencias, aislamiento y deduplicacion."""
import os
import smtplib
from dataclasses import replace
from uuid import uuid4

import pytest
from fierro_api import station_alerts as alerts

DSN = os.getenv("FIERRO_TEST_PG_DSN", "")
CONFIG = alerts.MailConfig("smtp.example.test", "avisos@example.test")


@pytest.mark.parametrize("port", [465, 587])
def test_correo_cifrado_con_datos_del_ultimo_reporte(monkeypatch, port):
    from datetime import UTC, datetime
    calls, messages = [], []

    class Client:
        def __init__(self, host, selected_port, **kwargs):
            assert host == CONFIG.host and selected_port == port and kwargs["timeout"] == 10
            if port == 465:
                assert kwargs["context"].check_hostname is True
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def starttls(self, *, context):
            assert context.check_hostname is True
            calls.append("tls")
        def login(self, username, password):
            calls.append("login")
        def send_message(self, message):
            messages.append(message)
            return {}

    monkeypatch.setattr(alerts.smtplib, "SMTP", Client)
    monkeypatch.setattr(alerts.smtplib, "SMTP_SSL", Client)
    notice = {"user_id": 1, "org_id": 2, "device_id": "norte", "org": "rancho",
              "last_seen": datetime(2026, 1, 1, tzinfo=UTC), "email": "ana@example.test",
              "silence_minutes": 15, "pending_count": 4}
    for _ in range(2):
        alerts.send_mail(replace(CONFIG, port=port, username="user", password="secret"), notice)
    assert messages[0]["To"] == notice["email"]
    assert messages[0]["Message-ID"] == messages[1]["Message-ID"]
    assert "Por enviar, en su último reporte: 4" in messages[0].get_content()
    assert "no confirma si sigue conectada" in messages[0].get_content()
    assert calls == (["tls", "login"] * 2 if port == 587 else ["login"] * 2)


def test_configuracion_sin_correo_y_sin_tls_no_habilita(monkeypatch):
    monkeypatch.setenv("FIERRO_SMTP_HOST", "")
    assert not alerts.mail_available()
    monkeypatch.setenv("FIERRO_SMTP_HOST", CONFIG.host)
    monkeypatch.setenv("FIERRO_SMTP_FROM", CONFIG.sender)
    monkeypatch.setenv("FIERRO_SMTP_PORT", "25")
    assert not alerts.mail_available()
    assert "secret" not in repr(replace(CONFIG, password="secret"))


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
    monkeypatch.setenv("FIERRO_SMTP_HOST", CONFIG.host)
    monkeypatch.setenv("FIERRO_SMTP_FROM", CONFIG.sender)
    monkeypatch.setenv("FIERRO_SMTP_PORT", "587")
    prefix = "avisos-" + uuid4().hex[:8]
    orgs = [prefix + suffix for suffix in ("a", "b", "demo")]
    org_ids, users, devices = [], [], []
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        for i, org in enumerate(orgs):
            cur.execute("INSERT INTO organizations(slug,name,es_demo) VALUES (%s,%s,%s) "
                        "RETURNING id", (org, org, i == 2))
            org_id = cur.fetchone()[0]
            org_ids.append(org_id)
            cur.execute("INSERT INTO ranches(org_id,slug,name) VALUES (%s,'uno','Uno') "
                        "RETURNING id", (org_id,))
            ranch_id = cur.fetchone()[0]
            device = org + "-device"
            devices.append(device)
            cur.execute("INSERT INTO devices(device_id,ranch_id,last_seen,pending_count) "
                        "VALUES (%s,%s,now()-interval '1 hour',7)", (device, ranch_id))
    for org, org_id in zip(orgs[:2], org_ids[:2], strict=True):
        user_id = create_user(DSN, email=org + "@example.test", org_slug=org)
        users.append(AuthUser(user_id, org + "@example.test", org_id, org, False,
                              demo_org_slug=orgs[2] if org == orgs[0] else None))
    store = build_store(dsn=DSN, db_path="")
    monkeypatch.setattr(main, "settings", replace(main.settings, dsn=DSN))
    monkeypatch.setattr(main, "store", store)
    main.app.dependency_overrides[main.current_user] = lambda: users[0]
    sent = []
    monkeypatch.setattr(alerts, "send_mail", lambda config, notice: sent.append(notice))
    try:
        with TestClient(main.app) as client:
            yield client, users, devices, orgs, main, sent
    finally:
        main.app.dependency_overrides.pop(main.current_user, None)
        store.close()
        with psycopg.connect(DSN) as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE org_id=ANY(%s)", (org_ids,))
            cur.execute("DELETE FROM devices WHERE device_id=ANY(%s)", (devices,))
            cur.execute("DELETE FROM ranches WHERE org_id=ANY(%s)", (org_ids,))
            cur.execute("DELETE FROM organizations WHERE id=ANY(%s)", (org_ids,))


def enable(client, minutes=10, **extra):
    response = client.put("/v1/station-alerts/preferences", json={
        "enabled": True, "silence_minutes": minutes, **extra})
    assert response.status_code == 200, response.text
    return response.json()


def sql(query, params=()):
    import psycopg
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        cur.execute(query, params)


def test_preferencias_aisladas_optativas_y_umbral(world, monkeypatch):
    client, users, _, orgs, main, _ = world
    assert not client.get("/v1/station-alerts/preferences").json()["enabled"]
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 0
    body = enable(client, 25)
    assert body["email"] == users[0].email
    assert client.get("/v1/devices").json()["silence_minutes"] == 25
    forged = client.get("/v1/station-alerts/preferences", params={"org": orgs[1]}).json()
    assert forged["org"] == orgs[0] and forged["enabled"]
    for bad in [0, 1441, 2.5, "10"]:
        assert client.put("/v1/station-alerts/preferences", json={
            "enabled": True, "silence_minutes": bad}).status_code == 422
    assert client.put("/v1/station-alerts/preferences", json={
        "enabled": True, "email": "otro@example.test"}).status_code == 422
    assert client.put("/v1/station-alerts/preferences", params={"org": orgs[2]},
                      json={"enabled": True}).status_code == 422
    main.app.dependency_overrides[main.current_user] = lambda: users[1]
    assert not client.get("/v1/station-alerts/preferences").json()["enabled"]
    main.app.dependency_overrides[main.current_user] = lambda: replace(users[0], is_superuser=True)
    assert client.get("/v1/station-alerts/preferences").status_code == 400
    monkeypatch.setenv("FIERRO_SMTP_HOST", "")
    assert client.put("/v1/station-alerts/preferences", params={"org": orgs[0]},
                      json={"enabled": True}).status_code == 422
    assert client.put("/v1/station-alerts/preferences", params={"org": orgs[0]},
                      json={"enabled": False}).status_code == 200


def test_un_aviso_por_episodio_y_otro_despues_de_nuevo_reporte(world):
    client, users, devices, _, _, sent = world
    enable(client)
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 1
    assert sent[0]["device_id"] == devices[0] and sent[0]["email"] == users[0].email
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 0
    assert client.put("/v1/station-alerts/preferences", json={"enabled": False}).status_code == 200
    enable(client)
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 0
    sql("UPDATE devices SET last_seen=now() WHERE device_id=%s", (devices[0],))
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 0
    sql("UPDATE devices SET last_seen=now()-interval '20 minutes' WHERE device_id=%s",
        (devices[0],))
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 1
    assert len(sent) == 2


def test_fallo_no_confirma_envio_reintenta_y_no_envia_si_se_recupera(world, monkeypatch):
    client, _, devices, _, _, sent = world
    enable(client)
    def fail(config, notice):
        raise smtplib.SMTPException("proveedor no disponible")
    monkeypatch.setattr(alerts, "send_mail", fail)
    assert alerts.dispatch(DSN, CONFIG)["failed"] == 1
    assert alerts.dispatch(DSN, CONFIG)["failed"] == 0  # Backoff, no tormenta de correos.
    monkeypatch.setattr(alerts, "send_mail", lambda config, notice: sent.append(notice))
    sql("UPDATE station_alert_deliveries SET next_attempt_at=now() WHERE device_id=%s",
        (devices[0],))
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 1
    sql("UPDATE devices SET last_seen=now()-interval '25 minutes' WHERE device_id=%s",
        (devices[0],))
    monkeypatch.setattr(alerts, "send_mail", fail)
    assert alerts.dispatch(DSN, CONFIG)["failed"] == 1
    sql("UPDATE station_alert_deliveries SET next_attempt_at=now() WHERE device_id=%s",
        (devices[0],))
    sql("UPDATE devices SET last_seen=now() WHERE device_id=%s", (devices[0],))
    assert alerts.dispatch(DSN, CONFIG)["failed"] == 0


def test_job_concurrente_cuenta_desactivada_y_estacion_trasladada(world):
    import psycopg
    client, users, devices, _, _, _ = world
    enable(client)
    with psycopg.connect(DSN, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_lock(%s)", (alerts.LOCK,))
        assert alerts.dispatch(DSN, CONFIG)["locked"] == 1
    sql("UPDATE users SET is_active=false WHERE id=%s", (users[0].id,))
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 0
    sql("UPDATE users SET is_active=true WHERE id=%s", (users[0].id,))
    sql("UPDATE devices SET ranch_id=(SELECT ranch_id FROM devices WHERE device_id=%s) "
        "WHERE device_id=%s", (devices[1], devices[0]))
    assert alerts.dispatch(DSN, CONFIG)["sent"] == 0
