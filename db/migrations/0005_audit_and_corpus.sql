-- Audit event log (append-only, hash-chained) and RAG corpus

CREATE TABLE IF NOT EXISTS audit_events (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firm_id       UUID REFERENCES firms(id) ON DELETE SET NULL,
    actor         TEXT NOT NULL,           -- agent name or user id
    action        TEXT NOT NULL,
    inputs_jsonb  JSONB DEFAULT '{}'::jsonb,
    sources_jsonb JSONB DEFAULT '{}'::jsonb,
    model_used    TEXT,
    human_diff_jsonb JSONB DEFAULT '{}'::jsonb,
    prev_hash     TEXT,
    this_hash     TEXT NOT NULL,
    ts            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Revoke UPDATE and DELETE from all roles; only INSERT is permitted
REVOKE UPDATE, DELETE ON audit_events FROM PUBLIC;
REVOKE UPDATE, DELETE ON audit_events FROM service_role;

CREATE TABLE IF NOT EXISTS corpus_chunks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id       TEXT NOT NULL,
    doc_type        TEXT NOT NULL,     -- 'act' | 'circular' | 'notification' | 'case_law'
    section_id      TEXT,
    circular_id     TEXT,
    effective_from  DATE,
    effective_to    DATE,              -- NULL means currently in force
    superseded_by   TEXT,
    text            TEXT NOT NULL,
    embedding       vector(3072),
    tenant_id       UUID REFERENCES firms(id) ON DELETE CASCADE  -- NULL = public law
);

-- Note: ivfflat/hnsw index types cap at 2000 dims; vector index deferred to Phase 4
-- (will use dimensionality reduction or pgvector upgrade at that point)

CREATE INDEX IF NOT EXISTS corpus_chunks_text_fts_idx
    ON corpus_chunks USING gin (to_tsvector('english', text));
