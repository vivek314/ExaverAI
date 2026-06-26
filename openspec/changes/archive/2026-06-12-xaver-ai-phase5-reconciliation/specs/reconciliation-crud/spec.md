## ADDED Requirements

### Requirement: save_reconciliation persists ReconResult to the reconciliations table
The `save_reconciliation(result: ReconResult) -> UUID` tool SHALL:
1. Serialise `result` to JSON (Decimal fields as strings)
2. Upsert into `reconciliations` with `(client_id, period, gstr_type)` as the conflict key — re-running reconciliation replaces the previous result for that period
3. Return the `id` (UUID) of the saved row
4. Use the service-role Supabase client (bypasses RLS — the reconciliation engine runs server-side)

#### Scenario: New reconciliation saved returns UUID
- **WHEN** `save_reconciliation` is called with a valid `ReconResult` for a new (client_id, period) combination
- **THEN** a UUID is returned and the row is present in `reconciliations`

#### Scenario: Re-running reconciliation updates existing row
- **WHEN** `save_reconciliation` is called twice for the same `(client_id, period, gstr_type)`
- **THEN** the second call updates the existing row (upsert) and returns the same UUID

### Requirement: reconciliations table has correct schema
The `reconciliations` table SHALL have: `id UUID PRIMARY KEY`, `client_id UUID REFERENCES clients(id)`, `period TEXT`, `gstr_type TEXT`, `result_jsonb JSONB`, `status TEXT DEFAULT 'draft'`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ`. If the current schema deviates, migration `0011_reconciliations_fix.sql` SHALL correct it.

#### Scenario: Reconciliation row is readable by the firm
- **WHEN** an authenticated user from the correct firm queries `reconciliations` for their client
- **THEN** the row is returned (RLS on `client_id → firm_id` chain)
