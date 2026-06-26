-- Phase 5: add missing columns and unique constraint to reconciliations

ALTER TABLE reconciliations
    ADD COLUMN IF NOT EXISTS gstr_type TEXT NOT NULL DEFAULT '2B',
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT now();

-- Remove stale DEFAULT on gstr_type (was only needed for the backfill)
ALTER TABLE reconciliations ALTER COLUMN gstr_type DROP DEFAULT;

-- Upsert key for save_reconciliation
ALTER TABLE reconciliations
    DROP CONSTRAINT IF EXISTS reconciliations_client_period_gstr_unique;

ALTER TABLE reconciliations
    ADD CONSTRAINT reconciliations_client_period_gstr_unique
    UNIQUE (client_id, period, gstr_type);
