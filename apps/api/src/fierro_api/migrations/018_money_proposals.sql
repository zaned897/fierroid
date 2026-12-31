-- #176: borradores incompletos fuera del ledger append-only de la etapa 1.
-- 017 reservado a avisos de estaciones. Una nota sigue siendo la fuente inmutable.
CREATE TABLE IF NOT EXISTS money_proposal_jobs (
  entry_id UUID PRIMARY KEY,
  org_id BIGINT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending','running','done','failed')),
  attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 3),
  available_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  lease_until TIMESTAMPTZ,
  lease_token UUID,
  error_code TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY(entry_id,org_id) REFERENCES journal_entries(entry_id,org_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_money_jobs_pending
  ON money_proposal_jobs(available_at,created_at) WHERE status IN ('pending','running');

CREATE TABLE IF NOT EXISTS money_proposals (
  proposal_id UUID PRIMARY KEY,
  org_id BIGINT NOT NULL,
  source_entry_id UUID NOT NULL,
  ordinal INTEGER NOT NULL CHECK (ordinal BETWEEN 0 AND 9),
  status TEXT NOT NULL DEFAULT 'propuesto'
    CHECK (status IN ('propuesto','confirmado','descartado')),
  data JSONB NOT NULL CHECK (jsonb_typeof(data)='object'),
  campos_supuestos TEXT[] NOT NULL,
  campos_pendientes TEXT[] NOT NULL,
  pregunta TEXT,
  model TEXT NOT NULL,
  model_version TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  confirmed_movement_id UUID,
  confirmation_edits JSONB,
  resolved_by BIGINT REFERENCES users(id) ON DELETE RESTRICT,
  resolved_at TIMESTAMPTZ,
  UNIQUE(source_entry_id,ordinal),
  FOREIGN KEY(source_entry_id,org_id)
    REFERENCES journal_entries(entry_id,org_id) ON DELETE RESTRICT,
  FOREIGN KEY(confirmed_movement_id,org_id)
    REFERENCES money_movements(movement_id,org_id) ON DELETE RESTRICT,
  CHECK ((status='propuesto' AND resolved_by IS NULL AND resolved_at IS NULL)
    OR (status<>'propuesto' AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL)),
  CHECK ((status='confirmado' AND confirmed_movement_id IS NOT NULL
          AND confirmation_edits IS NOT NULL)
    OR (status<>'confirmado' AND confirmed_movement_id IS NULL
          AND confirmation_edits IS NULL))
);
CREATE INDEX IF NOT EXISTS idx_money_proposals_org
  ON money_proposals(org_id,status,created_at DESC,proposal_id DESC);
