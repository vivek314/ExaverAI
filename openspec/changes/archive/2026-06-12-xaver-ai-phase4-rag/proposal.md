## Why

The Research and Q&A agents can't operate until there's a knowledge base to retrieve from. Phase 4 builds the full retrieval stack — ingestion, structure-aware chunking, pgvector embedding, and hybrid+rerank+date-filter search — seeded with real Indian GST law (CGST Act sections + Circular 183/2022). This is the backbone every legal-reasoning agent depends on.

## What Changes

- Add `/ingestion` service: corpus crawlers, structure-aware chunker (section→clause parent-child), OpenAI embedder, versioning/upsert logic
- Add four retrieval tools: `vector_search`, `keyword_search`, `rerank`, `effective_date_filter`
- Seed the `corpus_chunks` table with a real subset: CGST Act §16 (ITC eligibility), §17 (ITC reversal), §42/§43 (ITC reconciliation) + Circular 183/2022 (ITC timing mismatch guidance)
- Add pgvector HNSW index on `corpus_chunks.embedding` (≤2000-dim constraint requires dimension reduction or a separate 1536-dim model for indexing; addressed in design)
- Add `POST /dev/rag-test` acceptance route for end-to-end query verification

## Capabilities

### New Capabilities
- `corpus-ingestion`: structure-aware chunker (parent-child), OpenAI embedder, upsert-with-versioning pipeline for public law
- `vector-search-tool`: `vector_search(query, filters) -> Chunk[]` — pgvector cosine search with metadata filters, parent expansion
- `keyword-search-tool`: `keyword_search(query) -> Chunk[]` — Postgres full-text tsvector search
- `rerank-tool`: `rerank(query, chunks) -> Chunk[]` — cross-encoder rerank via `cross-encoder/ms-marco-MiniLM-L-6-v2` (local, no API call)
- `effective-date-filter-tool`: `effective_date_filter(chunks, period) -> Chunk[]` — drops provisions not in force for a given period

### Modified Capabilities
- `supabase-schema`: `corpus_chunks` gets a tsvector search column (`text_tsv`) and HNSW vector index — new indexed columns/triggers on existing table

## Impact

- New directory: `/ingestion/` — Python scripts for crawl, chunk, embed, upsert
- New files: `backend/app/tools/retrieval.py` — all four retrieval tools
- New file: `backend/app/schemas/retrieval.py` — `Chunk` Pydantic model
- New migration: `0009_corpus_fts.sql` — adds `text_tsv tsvector` column + GIN index + update trigger; defers vector index (2000-dim cap)
- Updated: `backend/requirements.txt` — `sentence-transformers`, `tiktoken`
- Updated: `ingestion/requirements.txt` — `openai`, `tiktoken`, `httpx`, `beautifulsoup4`, `lxml`
- No changes to OCR service, Auth, or existing CRUD tools
