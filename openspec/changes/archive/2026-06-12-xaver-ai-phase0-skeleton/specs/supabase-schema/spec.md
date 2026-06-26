## ADDED Requirements

### Requirement: pgvector extension enabled
The Supabase project SHALL have the `vector` extension enabled, allowing `vector(3072)` columns for embeddings.

#### Scenario: Extension is active after migration
- **WHEN** migrations are applied
- **THEN** `SELECT * FROM pg_extension WHERE extname = 'vector'` returns one row

### Requirement: All canonical tables created
The migration SHALL create all tables defined in PROJECT.md §3: `firms`, `users`, `clients`, `contacts`, `documents`, `filings`, `checklists`, `reconciliations`, `outputs`, `reviews`, `messages`, `audit_events`, `corpus_chunks`.

#### Scenario: Tables exist after migration
- **WHEN** migrations are applied to a fresh Supabase project
- **THEN** all 13 tables are present in the `public` schema

#### Scenario: corpus_chunks has embedding column
- **WHEN** the `corpus_chunks` table is inspected
- **THEN** it has an `embedding vector(3072)` column

### Requirement: Row-Level Security enabled on all tenant tables
RLS SHALL be enabled on every table that carries a `firm_id` column. The policy SHALL restrict SELECT/INSERT/UPDATE/DELETE to rows where `firm_id` matches the `firm_id` claim in the authenticated JWT.

#### Scenario: RLS is enabled on tenant tables
- **WHEN** `SELECT relname, relrowsecurity FROM pg_class WHERE relname IN ('clients','documents','filings','checklists','reconciliations','outputs','reviews','messages','audit_events')` is run
- **THEN** every row shows `relrowsecurity = true`

#### Scenario: Cross-tenant read is blocked
- **WHEN** a Supabase Auth user from firm A attempts to read rows belonging to firm B
- **THEN** zero rows are returned (tested in Phase 3 acceptance; migration must have policies in place)

### Requirement: corpus_chunks public law is world-readable
Rows in `corpus_chunks` where `tenant_id IS NULL` SHALL be readable by any authenticated user. Rows where `tenant_id = firm_id` SHALL be readable only by that firm.

#### Scenario: Public corpus is accessible across firms
- **WHEN** a user from any firm queries `corpus_chunks` WHERE `tenant_id IS NULL`
- **THEN** rows are returned without RLS error

### Requirement: audit_events is append-only
The `audit_events` table SHALL grant only INSERT to the service role. No UPDATE or DELETE permissions SHALL be granted at the table level.

#### Scenario: UPDATE on audit_events is denied
- **WHEN** an UPDATE is attempted on `audit_events` via the service role
- **THEN** the operation is rejected with a permission error

### Requirement: Migrations are versioned and idempotent
All schema changes SHALL live in numbered migration files under `/db/migrations/`. Re-running `supabase db push` against an already-migrated project SHALL be a no-op (no errors, no duplicate tables).

#### Scenario: Migration files are numbered sequentially
- **WHEN** `/db/migrations/` is listed
- **THEN** files follow the pattern `NNNN_description.sql` starting from `0001`

#### Scenario: Re-running migrations is safe
- **WHEN** `supabase db push` is run twice against the same project
- **THEN** the second run exits 0 without errors
