-- Output, review, and messaging tables

CREATE TABLE IF NOT EXISTS outputs (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firm_id          UUID NOT NULL REFERENCES firms(id) ON DELETE CASCADE,
    client_id        UUID REFERENCES clients(id) ON DELETE SET NULL,
    type             TEXT NOT NULL,  -- 'notice_reply' | 'follow_up' | 'workpaper' | 'recon' | 'qa'
    payload_jsonb    JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence_flag  TEXT NOT NULL DEFAULT 'review_needed',  -- 'high' | 'review_needed' | 'escalate'
    review_status    TEXT NOT NULL DEFAULT 'pending',        -- 'pending' | 'approved' | 'edited' | 'rejected'
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS reviews (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    output_id   UUID NOT NULL REFERENCES outputs(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action      TEXT NOT NULL,   -- 'approve' | 'edit' | 'reject'
    diff_jsonb  JSONB DEFAULT '{}'::jsonb,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS messages (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id   UUID REFERENCES clients(id) ON DELETE SET NULL,
    channel     TEXT NOT NULL,       -- 'whatsapp' | 'email'
    direction   TEXT NOT NULL,       -- 'inbound' | 'outbound'
    thread_id   TEXT,
    body        TEXT NOT NULL DEFAULT '',
    ts          TIMESTAMPTZ NOT NULL DEFAULT now()
);
