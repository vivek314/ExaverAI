-- Core tenant and client tables

CREATE TABLE IF NOT EXISTS firms (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT NOT NULL,
    deployment_config JSONB DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- users is managed by Supabase Auth; extend with firm_id and role
CREATE TABLE IF NOT EXISTS users (
    id       UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    firm_id  UUID NOT NULL REFERENCES firms(id) ON DELETE CASCADE,
    email    TEXT NOT NULL,
    role     TEXT NOT NULL DEFAULT 'staff'  -- 'admin' | 'ca' | 'staff'
);

CREATE TABLE IF NOT EXISTS clients (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firm_id           UUID NOT NULL REFERENCES firms(id) ON DELETE CASCADE,
    legal_name        TEXT NOT NULL,
    gstins            TEXT[] DEFAULT '{}',
    filing_frequency  TEXT NOT NULL DEFAULT 'monthly',  -- 'monthly' | 'qrmp'
    profile_jsonb     JSONB DEFAULT '{}'::jsonb,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS contacts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id   UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    channel     TEXT NOT NULL,   -- 'whatsapp' | 'email'
    address     TEXT NOT NULL,   -- phone number or email address
    verified    BOOLEAN NOT NULL DEFAULT false
);

CREATE INDEX IF NOT EXISTS contacts_address_idx ON contacts (address);
