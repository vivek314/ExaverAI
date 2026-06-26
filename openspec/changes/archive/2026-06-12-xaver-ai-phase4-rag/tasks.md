## 1. Schema Migration

- [x] 1.1 Create `db/migrations/0009_corpus_fts.sql`:
  - ALTER `corpus_chunks.embedding` from `vector(3072)` to `vector(1536)` (DROP + ADD — column is empty)
  - ADD `parent_id UUID REFERENCES corpus_chunks(id) ON DELETE CASCADE`
  - ADD `text_tsv tsvector`
  - CREATE trigger `tsvectorupdate` BEFORE INSERT OR UPDATE ON `corpus_chunks` running `to_tsvector('english', NEW.text)`
  - CREATE GIN index on `text_tsv`
  - CREATE HNSW index on `embedding vector_cosine_ops` with `m=16, ef_construction=64`
- [x] 1.2 Apply migration via Supabase MCP (`apply_migration`)
- [x] 1.3 Verify via `execute_sql`: confirm `embedding` is `vector(1536)`, `text_tsv` column exists, both indexes present

## 2. Seed Corpus Documents

- [x] 2.1 Create `ingestion/seed_corpus/` directory with 4 curated text files:
  - `cgst_act_s16.txt` — CGST Act §16 (ITC eligibility) full section text
  - `cgst_act_s17.txt` — CGST Act §17 (blocked/proportionate ITC)
  - `cgst_act_s42_s43.txt` — CGST Act §42/§43 (ITC reconciliation)
  - `circular_183_2022.txt` — GST Circular 183/15/2022-GST (ITC timing mismatch)
- [x] 2.2 Add metadata sidecar `ingestion/seed_corpus/manifest.json` with `source_id`, `doc_type`, `section_id`/`circular_id`, `effective_from`, `effective_to` for each file

## 3. Ingestion Script

- [x] 3.1 Create `ingestion/requirements.txt`: `openai>=1.0.0`, `supabase==2.10.0`, `tiktoken>=0.5.0`, `python-dotenv>=1.0.0`
- [x] 3.2 Create `ingestion/chunker.py` — `chunk_document(text, doc_type, max_tokens=400) -> list[dict]`: structure-aware splitter that produces parent + child chunks; for act sections splits on `\n\n` and sub-section markers `(1)`, `(a)`, `Explanation`; for circulars splits on numbered paragraphs
- [x] 3.3 Create `ingestion/embedder.py` — `embed_texts(texts: list[str]) -> list[list[float]]`: calls OpenAI `text-embedding-3-large` with `dimensions=1536`, batches up to 100 texts per call
- [x] 3.4 Create `ingestion/ingest.py` — main script: reads `manifest.json`, loads each seed file, calls `chunk_document`, calls `embed_texts`, upserts into `corpus_chunks` via Supabase service-role client, prints counts per source
- [x] 3.5 Run `python ingestion/ingest.py` from the project root — verify output shows chunk counts for all 4 sources, no errors

## 4. Retrieval Schema

- [x] 4.1 Create `backend/app/schemas/retrieval.py` — `Chunk` Pydantic model: `id: str`, `source_id: str`, `doc_type: str`, `section_id: str | None`, `circular_id: str | None`, `effective_from: str | None`, `effective_to: str | None`, `text: str`, `parent_id: str | None`, `score: float = 0.0`

## 5. Retrieval Tools

- [x] 5.1 Add `sentence-transformers>=2.2.0` to `backend/requirements.txt`
- [x] 5.2 Create `backend/app/tools/retrieval.py` with `effective_date_filter(chunks, period) -> list[Chunk]`: parse period (YYYY-MM → last day of month, YYYY-MM-DD → as-is), filter by `effective_from`/`effective_to`, raise `ValueError` on bad format
- [x] 5.3 Add `keyword_search(query, top_k=10) -> list[Chunk]` to `retrieval.py`: `plainto_tsquery` on `text_tsv`, order by `ts_rank`, service-role client, public law only
- [x] 5.4 Add `vector_search(query, top_k=10, filters=None) -> list[Chunk]` to `retrieval.py`: embed query at 1536-dim, pgvector cosine query, parent expansion (fetch parents of child results), service-role client
- [x] 5.5 Add module-level cross-encoder singleton and `rerank(query, chunks, top_k=5) -> list[Chunk]` to `retrieval.py`: RRF merge by id, cross-encoder score, return top_k

## 6. Acceptance Route

- [x] 6.1 Add `POST /dev/rag-test` to `backend/app/routers/dev.py` — accepts `query: str` and `period: str` query params, calls `vector_search` + `keyword_search`, passes combined results to `rerank`, applies `effective_date_filter`, returns top 5 chunks with scores

## 7. Rebuild and Verify

- [x] 7.1 Rebuild backend Docker image: `docker compose -f infra/docker-compose.yml build backend`
- [x] 7.2 Start the stack: `docker compose -f infra/docker-compose.yml up -d`
- [x] 7.3 Call `POST /dev/rag-test?query=ITC+timing+mismatch&period=2023-01` — verify top result contains `circular_id = "183/2022"`
- [x] 7.4 Verify effective-date filter: call `POST /dev/rag-test?query=ITC&period=2021-01` with a period before Circular 183 (`effective_from = 2022-12-27`) — circular should not appear in results
- [x] 7.5 Verify keyword search works standalone: call `POST /dev/rag-test?query=section+16+input+tax&period=2023-01` — verify chunks from `cgst-act-s16` appear
