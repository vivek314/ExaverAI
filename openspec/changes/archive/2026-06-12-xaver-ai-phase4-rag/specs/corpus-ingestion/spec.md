## ADDED Requirements

### Requirement: Chunk schema captures parent-child structure and metadata
Every row in `corpus_chunks` SHALL have: `id UUID`, `source_id TEXT` (e.g. "cgst-act-s16"), `doc_type TEXT` ("act_section" | "circular"), `section_id TEXT | NULL`, `circular_id TEXT | NULL`, `effective_from DATE | NULL`, `effective_to DATE | NULL`, `superseded_by TEXT | NULL`, `text TEXT`, `embedding vector(1536)`, `text_tsv tsvector`, `parent_id UUID | NULL` (NULL = parent row, non-NULL = child row pointing to parent), `tenant_id UUID | NULL` (NULL = public law).

#### Scenario: Parent row has parent_id = NULL
- **WHEN** a section-level chunk is inserted
- **THEN** its `parent_id` IS NULL and its `text` contains the full section text

#### Scenario: Child row references its parent
- **WHEN** a clause-level chunk is inserted
- **THEN** its `parent_id` equals the `id` of its parent section row

### Requirement: Ingestion script chunks GST law documents structure-aware
The ingestion script SHALL split Act sections on sub-section/clause boundaries (e.g. `(1)`, `(a)`, `Explanation`) producing child chunks of ≤400 tokens each. Circular paragraphs are numbered and each paragraph is one child chunk. The full section/circular is stored as the parent.

#### Scenario: CGST Act §16 produces parent + child chunks
- **WHEN** §16 of the CGST Act is ingested
- **THEN** at least one parent row with `source_id = "cgst-act-s16"` exists, and at least two child rows with `parent_id` pointing to it

#### Scenario: Circular 183/2022 has effective_from set
- **WHEN** Circular 183/2022 is ingested
- **THEN** its rows have `effective_from = '2022-12-27'` and `circular_id = "183/2022"`

### Requirement: Embeddings use text-embedding-3-large at 1536 dimensions
The ingestion script SHALL call OpenAI `text-embedding-3-large` with `dimensions=1536` for every child chunk. Parent rows SHALL also be embedded (same model/dimensions) for retrieval completeness. Embeddings SHALL be stored in the `embedding vector(1536)` column.

#### Scenario: Embedding dimension matches column
- **WHEN** a chunk is inserted with its embedding
- **THEN** `array_length(embedding::float[], 1) = 1536`

### Requirement: Ingestion is idempotent via upsert on source_id + section_id
Re-running the ingestion script SHALL update existing chunks rather than creating duplicates. The upsert key is `(source_id, section_id)` for act sections and `(source_id, circular_id)` for circulars.

#### Scenario: Re-running ingestion does not duplicate rows
- **WHEN** the ingestion script runs twice against the same database
- **THEN** the count of rows for each `source_id` is the same after both runs
