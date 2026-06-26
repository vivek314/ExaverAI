## ADDED Requirements

### Requirement: pgvector extension enabled
The Supabase project SHALL have the `vector` extension enabled. The `corpus_chunks.embedding` column SHALL be `vector(1536)` (not 3072) to stay within the HNSW index 2000-dimension cap while using OpenAI `text-embedding-3-large` with `dimensions=1536`.

#### Scenario: Extension is active after migration
- **WHEN** migrations are applied
- **THEN** `SELECT * FROM pg_extension WHERE extname = 'vector'` returns one row

#### Scenario: Embedding column is 1536-dimensional
- **WHEN** the `corpus_chunks` table is inspected after migration 0009
- **THEN** the `embedding` column type is `vector(1536)`

### Requirement: All canonical tables created
The migration SHALL create all tables defined in PROJECT.md §3: `firms`, `users`, `clients`, `contacts`, `documents`, `filings`, `checklists`, `reconciliations`, `outputs`, `reviews`, `messages`, `audit_events`, `corpus_chunks`.

#### Scenario: Tables exist after migration
- **WHEN** migrations are applied to a fresh Supabase project
- **THEN** all 13 tables are present in the `public` schema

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

### Requirement: users table links Supabase Auth to firm membership
The `users` table SHALL have a row for every firm member, with `id` referencing `auth.users(id)`. A custom access token hook function SHALL be registered in Supabase so that `firm_id` is injected into the JWT at login time by looking up the user's row in this table.

#### Scenario: User row exists for authenticated user
- **WHEN** a user is created in Supabase Auth and a corresponding row is inserted into `users`
- **THEN** the user can log in and their JWT contains `firm_id`

#### Scenario: users table has correct foreign key constraint
- **WHEN** a row is inserted into `users` with an `id` that does not exist in `auth.users`
- **THEN** the insert fails with a foreign key violation

### Requirement: corpus_chunks has full-text search column and GIN index
The `corpus_chunks` table SHALL have a `text_tsv tsvector` column maintained by a Postgres trigger (`tsvectorupdate`) that runs `to_tsvector('english', text)` on INSERT and UPDATE. A GIN index on `text_tsv` SHALL exist for sub-10ms keyword queries.

#### Scenario: text_tsv populated on insert
- **WHEN** a row is inserted into `corpus_chunks` with non-empty `text`
- **THEN** `text_tsv` is a non-NULL tsvector after insert (populated by trigger)

#### Scenario: GIN index exists
- **WHEN** `pg_indexes` is queried for `corpus_chunks`
- **THEN** an index of type GIN on `text_tsv` is present

### Requirement: corpus_chunks has HNSW vector index
An HNSW index SHALL exist on `corpus_chunks(embedding vector_cosine_ops)` to accelerate approximate nearest-neighbour search. The index SHALL use `m=16, ef_construction=64`.

#### Scenario: HNSW index exists
- **WHEN** `pg_indexes` is queried for `corpus_chunks`
- **THEN** an index using `hnsw` access method on `embedding` is present

### Requirement: corpus_chunks has parent_id self-reference column
The `corpus_chunks` table SHALL have a `parent_id UUID REFERENCES corpus_chunks(id) ON DELETE CASCADE` column (NULL = parent row, non-NULL = child row). This enables the parent-document retrieval pattern.

#### Scenario: Child references parent
- **WHEN** a child chunk is inserted with a valid `parent_id`
- **THEN** the foreign key constraint is satisfied and the row is stored

### Requirement: reconciliations table has Phase 5 schema
The `reconciliations` table SHALL have all columns: `id UUID PRIMARY KEY`, `client_id UUID REFERENCES clients(id)`, `period TEXT NOT NULL`, `gstr_type TEXT NOT NULL`, `result_jsonb JSONB`, `status TEXT DEFAULT 'draft'`, `created_at TIMESTAMPTZ DEFAULT now()`, `updated_at TIMESTAMPTZ DEFAULT now()`. Migration `0011_reconciliations_fix.sql` SHALL apply if any column is missing. A UNIQUE constraint on `(client_id, period, gstr_type)` SHALL exist to support idempotent upserts.

#### Scenario: reconciliations table exists with correct columns after Phase 5 migration
- **WHEN** `SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'reconciliations'` is run
- **THEN** all required columns are present with the correct types

#### Scenario: Upsert on (client_id, period, gstr_type) works
- **WHEN** a UNIQUE constraint on `(client_id, period, gstr_type)` exists
- **THEN** an upsert with `ON CONFLICT (client_id, period, gstr_type) DO UPDATE` succeeds without error

### Requirement: LangGraph checkpointer tables
The migration `0012_langgraph_checkpointer.sql` SHALL create the three tables required by `langgraph-checkpoint-postgres`: `checkpoints`, `checkpoint_blobs`, and `checkpoint_writes`. All three SHALL be created with `CREATE TABLE IF NOT EXISTS` so the migration is idempotent. The exact schema SHALL be taken from the `langgraph-checkpoint-postgres` package source at build time; do not hardcode from memory.

#### Scenario: Tables exist after migration
- **WHEN** migration `0012_langgraph_checkpointer.sql` is applied to Supabase
- **THEN** `SELECT table_name FROM information_schema.tables WHERE table_name IN ('checkpoints', 'checkpoint_blobs', 'checkpoint_writes')` returns 3 rows

#### Scenario: Migration is idempotent
- **WHEN** migration `0012_langgraph_checkpointer.sql` is applied a second time
- **THEN** no error is raised (IF NOT EXISTS prevents duplicate-table errors)

#### Scenario: Rollback drops checkpointer tables
- **WHEN** the migration is rolled back
- **THEN** all three tables are dropped; existing application tables (`reconciliations`, `corpus_chunks`, etc.) are unaffected
