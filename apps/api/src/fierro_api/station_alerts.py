"""Preferencias y envio independiente del navegador (#98).

Un aviso por usuario/organizacion/estacion/ultimo reporte. No demuestra conexion
ni diagnostica la causa. Solo envia a usuarios activos que optaron por recibirlo.
"""
from __future__ import annotations

import argparse
import logging
import os
import smtplib
import ssl
from dataclasses import dataclass, field
from datetime import UTC
from email.message import EmailMessage
from hashlib import sha256
from time import monotonic, sleep
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from fierro_api.animals import _org_id
from fierro_api.db import require_row

DEFAULT_MINUTES = 10
LOCK = 8_113_798  # Solo serializa este job, nunca captura/heartbeat/migraciones.
logger = logging.getLogger(__name__)


class PreferencesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = Field(strict=True)
    silence_minutes: int = Field(default=DEFAULT_MINUTES, ge=1, le=1440, strict=True)


class PreferencesOut(PreferencesIn):
    org: str
    email: str
    available: bool
    demo: bool


@dataclass(frozen=True)
class MailConfig:
    host: str
    sender: str
    port: int = 587
    username: str = ""
    password: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> MailConfig:
        config = cls(host=os.getenv("FIERRO_SMTP_HOST", "").strip(),
                     sender=os.getenv("FIERRO_SMTP_FROM", "").strip(),
                     port=int(os.getenv("FIERRO_SMTP_PORT", "587")),
                     username=os.getenv("FIERRO_SMTP_USER", ""),
                     password=os.getenv("FIERRO_SMTP_PASSWORD", ""))
        if not config.host or not config.sender or config.port not in (465, 587):
            raise ValueError("Configura SMTP con remitente y puerto TLS 465 o STARTTLS 587")
        return config


def mail_available() -> bool:
    try:
        MailConfig.from_env()
    except ValueError:
        return False
    return True


def preferences(dsn: str, *, user_id: int, org: str, email: str,
                update: PreferencesIn | None = None) -> dict[str, Any]:
    import psycopg
    from psycopg.rows import dict_row

    available = mail_available()
    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        org_id = _org_id(cur, org)
        cur.execute("SELECT es_demo FROM organizations WHERE id=%s", (org_id,))
        demo = bool(require_row(cur.fetchone(), "organizacion")["es_demo"]) or org == "demo"
        if update is not None:
            if update.enabled and (demo or not available):
                raise ValueError(
                    "Los avisos por correo no están disponibles para esta organización"
                )
            cur.execute("""INSERT INTO station_alert_preferences
                           (user_id,org_id,enabled,silence_minutes) VALUES (%s,%s,%s,%s)
                           ON CONFLICT(user_id,org_id) DO UPDATE SET
                           enabled=EXCLUDED.enabled, silence_minutes=EXCLUDED.silence_minutes""",
                        (user_id, org_id, update.enabled, update.silence_minutes))
        cur.execute("SELECT enabled,silence_minutes FROM station_alert_preferences "
                    "WHERE user_id=%s AND org_id=%s", (user_id, org_id))
        row = cur.fetchone() or {"enabled": False, "silence_minutes": DEFAULT_MINUTES}
    return {**row, "org": org, "email": email, "available": available and not demo, "demo": demo}


def threshold(dsn: str, *, user_id: int, org: str) -> int:
    import psycopg
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""SELECT p.silence_minutes FROM station_alert_preferences p
                       JOIN organizations o ON o.id=p.org_id
                       WHERE p.user_id=%s AND o.slug=%s""", (user_id, org))
        row = cur.fetchone()
    return row[0] if row else DEFAULT_MINUTES


def send_mail(config: MailConfig, notice: dict[str, Any]) -> None:
    message = EmailMessage()
    message["From"] = config.sender
    message["To"] = notice["email"]
    message["Subject"] = "Fierro: una estación está sin reporte"
    identity = ":".join(str(notice[k]) for k in ("user_id", "org_id", "device_id", "last_seen"))
    message["Message-ID"] = f"<fierro-{sha256(identity.encode()).hexdigest()}@station-alerts>"
    message.set_content(
        f"La estación {notice['device_id']} de {notice['org']} está Sin reporte.\n"
        f"Último reporte (UTC): {notice['last_seen'].astimezone(UTC).isoformat()}.\n"
        f"Umbral elegido: {notice['silence_minutes']} minutos.\n"
        f"Por enviar, en su último reporte: {notice['pending_count']}.\n\n"
        "Esto no confirma si sigue conectada ni la causa del silencio. Revisa la luz y la señal.\n"
        "Puedes desactivar estos avisos en Estaciones → Avisos por correo.\n"
    )
    context = ssl.create_default_context()
    client: smtplib.SMTP
    if config.port == 465:
        client = smtplib.SMTP_SSL(config.host, config.port, timeout=10, context=context)
    else:
        client = smtplib.SMTP(config.host, config.port, timeout=10)
    with client:
        if config.port == 587:
            client.starttls(context=context)
        if config.username:
            client.login(config.username, config.password)
        refused = client.send_message(message)
        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)


def dispatch(dsn: str, config: MailConfig, *, limit: int = 50) -> dict[str, int]:
    """Reevalua elegibilidad antes de cada envio. Fallos persisten con backoff.

    El lock de sesion evita dos jobs simultaneos. SMTP es al-menos-una-vez:
    una caida entre el ACK y el commit puede repetir un aviso; Message-ID es estable.
    """
    import psycopg
    from psycopg.rows import dict_row

    counts = {"sent": 0, "failed": 0, "locked": 0}
    started = monotonic()
    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_lock(%s) AS locked", (LOCK,))
        if not require_row(cur.fetchone(), "lock de avisos")["locked"]:
            return {**counts, "locked": 1}
        try:
            # Cada vuelta vuelve a consultar estado, preferencias y destinatario.
            for _ in range(limit):
                if monotonic() - started > 45:
                    break
                cur.execute("""
                    SELECT p.user_id,p.org_id,p.silence_minutes,u.email,o.slug AS org,
                           d.device_id,d.last_seen,d.pending_count
                    FROM station_alert_preferences p JOIN users u ON u.id=p.user_id
                    JOIN organizations o ON o.id=p.org_id
                    JOIN ranches r ON r.org_id=o.id JOIN devices d ON d.ranch_id=r.id
                    LEFT JOIN station_alert_deliveries a ON a.user_id=p.user_id
                      AND a.org_id=p.org_id AND a.device_id=d.device_id AND a.last_seen=d.last_seen
                    WHERE p.enabled AND u.is_active AND (u.is_superuser OR u.org_id=p.org_id)
                      AND NOT o.es_demo AND o.slug<>'demo'
                      AND d.last_seen < now() - p.silence_minutes * interval '1 minute'
                      AND a.sent_at IS NULL
                      AND (a.next_attempt_at IS NULL OR a.next_attempt_at<=now())
                    ORDER BY COALESCE(a.next_attempt_at,d.last_seen),p.user_id,d.device_id LIMIT 1
                """)
                notice = cur.fetchone()
                if not notice:
                    break
                key = tuple(notice[k] for k in ("user_id", "org_id", "device_id", "last_seen"))
                cur.execute("""INSERT INTO station_alert_deliveries
                               (user_id,org_id,device_id,last_seen,attempts,next_attempt_at)
                               VALUES (%s,%s,%s,%s,1,now()+interval '1 minute')
                               ON CONFLICT(user_id,org_id,device_id,last_seen) DO UPDATE SET
                               attempts=station_alert_deliveries.attempts+1,
                               next_attempt_at=now()+LEAST(60,station_alert_deliveries.attempts*5)
                                 * interval '1 minute'""", key)
                try:
                    send_mail(config, notice)
                except (OSError, smtplib.SMTPException, ValueError):
                    counts["failed"] += 1
                    # No imprimir el destinatario, credenciales ni respuestas del proveedor.
                    logger.error("No se pudo enviar un aviso; se reintentara con backoff")
                else:
                    cur.execute("""UPDATE station_alert_deliveries SET sent_at=now()
                                   WHERE user_id=%s AND org_id=%s
                                     AND device_id=%s AND last_seen=%s""",
                                key)
                    counts["sent"] += 1
        finally:
            cur.execute("SELECT pg_advisory_unlock(%s)", (LOCK,))
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Enviar avisos optativos de estaciones sin reporte"
    )
    parser.add_argument("--limit", type=int, default=50, choices=range(1, 501), metavar="1..500")
    parser.add_argument("--watch", action="store_true", help="Revisar cada 60 segundos")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    dsn = os.getenv("FIERRO_API_DSN", "").strip()
    if not dsn:
        parser.error("FIERRO_API_DSN es obligatorio")
    try:
        config = MailConfig.from_env()
    except ValueError as exc:
        parser.error(str(exc))
    while True:
        counts = dispatch(dsn, config, limit=args.limit)
        logger.info("Avisos: enviados=%d fallidos=%d otro_job=%d", *counts.values())
        if not args.watch:
            if counts["failed"]:
                raise SystemExit(1)
            return
        sleep(60)


if __name__ == "__main__":
    main()
