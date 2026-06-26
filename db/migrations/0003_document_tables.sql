-- Document, filing, checklist, and reconciliation tables

CREATE TABLE IF NOT EXISTS documents (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firm_id              UUID NOT NULL REFERENCES firms(id) ON DELETE CASCADE,
    client_id            UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    type                 TEXT NOT NULL,        -- 'invoice' | 'gstr' | 'notice' | etc.
    period               TEXT,                 -- e.g. '2025-09'
    source_message_id    UUID,                 -- FK to messages; nullable for uploads
    storage_path         TEXT NOT NULL,        -- Supabase Storage path
    extracted_fields_jsonb JSONB DEFAULT '{}'::jsonb,
    ocr_confidence       NUMERIC(5,4),         -- 0.0 – 1.0
    status               TEXT NOT NULL DEFAULT 'pending',
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS filings (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id   UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    type        TEXT NOT NULL,    -- 'GSTR-1' | 'GSTR-3B' | 'GSTR-9' | 'ITR' | etc.
    period      TEXT NOT NULL,
    due_date    DATE,
    status      TEXT NOT NULL DEFAULT 'pending',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS checklists (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id         UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    filing_id         UUID REFERENCES filings(id) ON DELETE SET NULL,
    required_doc_type TEXT NOT NULL,
    satisfied         BOOLEAN NOT NULL DEFAULT false,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS reconciliations (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id   UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    period      TEXT NOT NULL,
    result_jsonb JSONB DEFAULT '{}'::jsonb,
    status      TEXT NOT NULL DEFAULT 'pending',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
