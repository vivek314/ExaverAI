## ADDED Requirements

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
