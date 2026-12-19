-- Avisos optativos por usuario y organizacion. Sin preferencias no se envia correo.
CREATE TABLE IF NOT EXISTS station_alert_preferences (
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  org_id BIGINT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  enabled BOOLEAN NOT NULL DEFAULT false,
  silence_minutes INTEGER NOT NULL DEFAULT 10 CHECK (silence_minutes BETWEEN 1 AND 1440),
  PRIMARY KEY(user_id, org_id)
);

-- Un ultimo reporte identifica un episodio de silencio; el ACK SMTP confirma el envio.
CREATE TABLE IF NOT EXISTS station_alert_deliveries (
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  org_id BIGINT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  device_id TEXT NOT NULL REFERENCES devices(device_id) ON DELETE CASCADE,
  last_seen TIMESTAMPTZ NOT NULL,
  sent_at TIMESTAMPTZ,
  attempts INTEGER NOT NULL DEFAULT 0,
  next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(user_id, org_id, device_id, last_seen)
);
