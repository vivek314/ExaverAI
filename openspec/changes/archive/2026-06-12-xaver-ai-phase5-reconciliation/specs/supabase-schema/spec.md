## MODIFIED Requirements

### Requirement: reconciliations table schema is verified and corrected if needed
The `reconciliations` table (defined in Phase 0 migrations) SHALL be confirmed to have all columns required by Phase 5: `id UUID PRIMARY KEY`, `client_id UUID REFERENCES clients(id)`, `period TEXT NOT NULL`, `gstr_type TEXT NOT NULL`, `result_jsonb JSONB`, `status TEXT DEFAULT 'draft'`, `created_at TIMESTAMPTZ DEFAULT now()`, `updated_at TIMESTAMPTZ DEFAULT now()`. A migration `0011_reconciliations_fix.sql` SHALL be applied if any column is missing or incorrectly typed.

#### Scenario: reconciliations table exists with correct columns after Phase 5 migration
- **WHEN** `SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'reconciliations'` is run
- **THEN** all required columns are present with the correct types

#### Scenario: Upsert on (client_id, period, gstr_type) works
- **WHEN** a UNIQUE constraint on `(client_id, period, gstr_type)` exists
- **THEN** an upsert with `ON CONFLICT (client_id, period, gstr_type) DO UPDATE` succeeds without error
