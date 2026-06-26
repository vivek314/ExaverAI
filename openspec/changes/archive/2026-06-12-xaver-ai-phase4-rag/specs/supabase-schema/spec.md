## MODIFIED Requirements

### Requirement: pgvector extension enabled
The Supabase project SHALL have the `vector` extension enabled. The `corpus_chunks.embedding` column SHALL be `vector(1536)` (not 3072) to stay within the HNSW index 2000-dimension cap while using OpenAI `text-embedding-3-large` with `dimensions=1536`.

#### Scenario: Extension is active after migration
- **WHEN** migrations are applied
- **THEN** `SELECT * FROM pg_extension WHERE extname = 'vector'` returns one row

#### Scenario: Embedding column is 1536-dimensional
- **WHEN** the `corpus_chunks` table is inspected after migration 0009
- **THEN** the `embedding` column type is `vector(1536)`

## ADDED Requirements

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
