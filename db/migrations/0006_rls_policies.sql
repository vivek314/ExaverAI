-- Enable RLS on all tenant tables and set up policies

-- Helper: extract firm_id from JWT claim
-- All policies use: firm_id = (auth.jwt() ->> 'firm_id')::uuid

DO $$
DECLARE
    tenant_tables TEXT[] := ARRAY[
        'firms', 'clients', 'contacts', 'documents', 'filings',
        'checklists', 'reconciliations', 'outputs', 'reviews',
        'messages', 'audit_events'
    ];
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY tenant_tables LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tbl);
    END LOOP;
END $$;

-- firms: a firm can only see itself
CREATE POLICY firms_tenant_isolation ON firms
    USING (id = (auth.jwt() ->> 'firm_id')::uuid);

-- users: scoped to firm
CREATE POLICY users_tenant_isolation ON users
    USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid);

-- clients
CREATE POLICY clients_tenant_isolation ON clients
    USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid);

-- contacts (via clients)
CREATE POLICY contacts_tenant_isolation ON contacts
    USING (
        client_id IN (
            SELECT id FROM clients
            WHERE firm_id = (auth.jwt() ->> 'firm_id')::uuid
        )
    );

-- documents
CREATE POLICY documents_tenant_isolation ON documents
    USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid);

-- filings (via clients)
CREATE POLICY filings_tenant_isolation ON filings
    USING (
        client_id IN (
            SELECT id FROM clients
            WHERE firm_id = (auth.jwt() ->> 'firm_id')::uuid
        )
    );

-- checklists (via clients)
CREATE POLICY checklists_tenant_isolation ON checklists
    USING (
        client_id IN (
            SELECT id FROM clients
            WHERE firm_id = (auth.jwt() ->> 'firm_id')::uuid
        )
    );

-- reconciliations (via clients)
CREATE POLICY reconciliations_tenant_isolation ON reconciliations
    USING (
        client_id IN (
            SELECT id FROM clients
            WHERE firm_id = (auth.jwt() ->> 'firm_id')::uuid
        )
    );

-- outputs
CREATE POLICY outputs_tenant_isolation ON outputs
    USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid);

-- reviews (via outputs)
CREATE POLICY reviews_tenant_isolation ON reviews
    USING (
        output_id IN (
            SELECT id FROM outputs
            WHERE firm_id = (auth.jwt() ->> 'firm_id')::uuid
        )
    );

-- messages (via clients)
CREATE POLICY messages_tenant_isolation ON messages
    USING (
        client_id IN (
            SELECT id FROM clients
            WHERE firm_id = (auth.jwt() ->> 'firm_id')::uuid
        )
    );

-- audit_events: firm-scoped; INSERT-only enforced by REVOKE in 0005
CREATE POLICY audit_events_tenant_isolation ON audit_events
    FOR SELECT
    USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid);

CREATE POLICY audit_events_insert ON audit_events
    FOR INSERT
    WITH CHECK (firm_id = (auth.jwt() ->> 'firm_id')::uuid);

-- corpus_chunks:
--   public law (tenant_id IS NULL) readable by all authenticated users
--   private law (tenant_id = firm_id) scoped to that firm
ALTER TABLE corpus_chunks ENABLE ROW LEVEL SECURITY;

CREATE POLICY corpus_public_readable ON corpus_chunks
    FOR SELECT
    USING (tenant_id IS NULL);

CREATE POLICY corpus_private_scoped ON corpus_chunks
    FOR SELECT
    USING (tenant_id = (auth.jwt() ->> 'firm_id')::uuid);

CREATE POLICY corpus_private_insert ON corpus_chunks
    FOR INSERT
    WITH CHECK (
        tenant_id IS NULL
        OR tenant_id = (auth.jwt() ->> 'firm_id')::uuid
    );
