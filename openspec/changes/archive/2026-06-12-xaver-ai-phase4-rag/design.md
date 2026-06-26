## Context

`corpus_chunks` exists with `embedding vector(3072)` and RLS (public law readable by all). No data, no FTS column, no index. The backend has OpenAI wired. Phase 4 fills the table with real GST law and adds the four retrieval tools the Research agent needs.

**Source documents for the seed corpus:**
- **CGST Act §16** — ITC eligibility conditions (the most-queried provision in GST notices)
- **CGST Act §17** — Blocked/proportionate ITC
- **CGST Act §42/§43** — ITC reconciliation (GSTR-2A/3B matching, the reconciliation notice context)
- **GST Circular 183/2022** — CBIC guidance on ITC timing mismatches (dated 27 Dec 2022; `effective_from = 2022-12-27`)

These will be fetched from public CBIC/IndiaCode sources or hardcoded as curated text if fetch is unreliable at build time.

**pgvector index constraint:** `ivfflat` and `hnsw` index types cap at 2000 dimensions. `text-embedding-3-large` produces 3072-dim vectors. Resolution: use `text-embedding-3-large` with the `dimensions=1536` parameter (OpenAI supports truncated embeddings that preserve quality). This lets us embed at 1536 dims, store in a `vector(1536)` column, and index with HNSW. The migration alters the column type.

## Goals / Non-Goals

**Goals:**
- Seed corpus with 4 real GST law documents, structure-aware chunked into parent+child rows
- `vector_search`, `keyword_search`, `rerank`, `effective_date_filter` tools working end-to-end
- Query "ITC timing mismatch" returns Circular 183/2022 with confidence
- Effective-date filter correctly drops a provision whose `effective_to` precedes the query period

**Non-Goals:**
- Full CGST Act ingestion (just the 4 sections above for Phase 4 seed)
- Runtime freshness crawler / scheduled re-ingestion (Phase 4 is one-shot seed; the ingestion service runs manually)
- Firm-private corpus (tenant_id ≠ NULL) — public law only in Phase 4
- HyDE query expansion — deferred to Phase 7

## Decisions

**D1: `text-embedding-3-large` at `dimensions=1536` instead of 3072**
OpenAI's Matryoshka embeddings allow truncation while preserving relative ordering. 1536-dim fits HNSW's 2000-dim cap while retaining strong retrieval quality (marginal accuracy drop vs full 3072). The `corpus_chunks.embedding` column is altered from `vector(3072)` to `vector(1536)` in migration 0009. This is a breaking schema change — the column must be recreated (it's empty at this point, so no data migration needed).

**D2: Structure-aware chunking — section as parent, clause/paragraph as child**
Each legal document is split on its natural structure (§ section headings for Acts; numbered paragraphs for circulars). Children are embedded individually for retrieval precision. Each child stores `parent_id` pointing to the full section row (also in `corpus_chunks`). At retrieval time, matched children trigger a parent fetch — the agent reasons over the full section, not just the matched clause.

**D3: Cross-encoder rerank via `cross-encoder/ms-marco-MiniLM-L-6-v2` (local model)**
A lightweight ~22M-param cross-encoder from Sentence-Transformers, runs on CPU in ~50ms for 20 candidates. No external API, no latency risk, free. Alternative: Cohere Rerank API — rejected for now (adds a dependency and cost; revisit if quality is insufficient).

**D4: FTS via Postgres `tsvector` + GIN index, not a separate search engine**
The corpus is small (hundreds of chunks at Phase 4 scale, thousands at full scale). A `tsvector` column with GIN index on `corpus_chunks` gives sub-10ms keyword search without Elasticsearch/OpenSearch operational complexity. The `tsvector` uses the `english` config; for Hindi legal terms, the `simple` config is a fallback.

**D5: Ingestion as a standalone Python script, not a FastAPI endpoint**
One-shot seed at Phase 4. The ingestion pipeline doesn't need to be callable over HTTP yet — it runs as `python ingest.py` in the `/ingestion/` directory. The HTTP interface (for the scheduled runtime job) lands in Phase 9.

**D6: Reciprocal Rank Fusion (RRF) to merge vector + keyword results**
RRF is parameter-free, well-tested for hybrid search, and needs no tuning. Formula: `score(d) = Σ 1/(k + rank(d))` with k=60. Implemented in Python in `retrieval.py` before reranking.

## Risks / Trade-offs

**[Risk] CBIC/IndiaCode URLs may be blocked from Docker container** → Mitigation: curate the 4 seed documents as static text files in `/ingestion/seed_corpus/` as fallback. The ingest script tries HTTP first, falls back to static files.

**[Risk] `vector(3072)` → `vector(1536)` ALTER requires DROP+RECREATE** → Mitigation: column is empty (no data yet), so `ALTER TABLE corpus_chunks DROP COLUMN embedding; ALTER TABLE corpus_chunks ADD COLUMN embedding vector(1536);` is safe.

**[Risk] Cross-encoder model download (~22MB) on first run** → Mitigation: sentence-transformers caches the model in `~/.cache/`. In Docker, add a model pre-download step to the backend image to avoid cold-start latency.

**[Risk] RLS on corpus_chunks requires authenticated JWT for public law reads** → Mitigation: retrieval tools use the service-role client (bypasses RLS), which is correct for server-side agent calls. The service role can read all public law rows.

## Migration Plan

1. Apply `0009_corpus_fts.sql` via MCP — alters embedding column to 1536-dim, adds `text_tsv`, GIN index, HNSW index, update trigger
2. Run `python ingestion/ingest.py` — fetches/reads seed docs, chunks, embeds, upserts into `corpus_chunks`
3. Rebuild backend with `sentence-transformers` added to requirements
4. Run `POST /dev/rag-test?query=ITC+timing+mismatch&period=2023-01` — verify top result is Circular 183/2022
