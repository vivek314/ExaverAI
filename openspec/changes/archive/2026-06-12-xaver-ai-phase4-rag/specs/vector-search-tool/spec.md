## ADDED Requirements

### Requirement: Chunk schema for retrieval output
The `Chunk` Pydantic model returned by all retrieval tools SHALL have: `id: str`, `source_id: str`, `doc_type: str`, `section_id: str | None`, `circular_id: str | None`, `effective_from: str | None` (ISO-8601 date), `effective_to: str | None`, `text: str`, `parent_id: str | None`, `score: float` (retrieval score, higher = more relevant).

#### Scenario: Chunk model validates required fields
- **WHEN** a `Chunk` is constructed without `text`
- **THEN** a Pydantic `ValidationError` is raised

### Requirement: vector_search returns top-k chunks by cosine similarity
The `vector_search(query: str, top_k: int = 10, filters: dict | None = None) -> list[Chunk]` tool SHALL:
1. Embed `query` using OpenAI `text-embedding-3-large` at `dimensions=1536`
2. Query `corpus_chunks` using pgvector cosine distance (`<=>`) ordered by ascending distance
3. Filter to `tenant_id IS NULL` (public law) unless `filters` specifies otherwise
4. Apply any additional `filters` as equality conditions on metadata columns
5. Return at most `top_k` results as `Chunk` objects with `score = 1 - cosine_distance`

#### Scenario: Query returns relevant chunk
- **WHEN** `vector_search("ITC timing mismatch")` is called against a seeded corpus
- **THEN** at least one returned chunk has `circular_id = "183/2022"` in the top 5 results

#### Scenario: filters parameter restricts by doc_type
- **WHEN** `vector_search("ITC", filters={"doc_type": "act_section"})` is called
- **THEN** all returned chunks have `doc_type = "act_section"`

### Requirement: vector_search expands child results to parent chunks
After retrieval, `vector_search` SHALL fetch the parent chunk for every child result (where `parent_id IS NOT NULL`) and include parent rows in the returned list (deduplicated). Parent rows appear after their children in the result list and are flagged with `score = 0.0` to distinguish them from directly matched rows.

#### Scenario: Child match includes parent
- **WHEN** a child chunk is in the top-k results
- **THEN** its parent row is also present in the returned list
