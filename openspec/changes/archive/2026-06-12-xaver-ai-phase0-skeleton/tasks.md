## 1. Repo Structure

- [x] 1.1 Create top-level directories: `backend/`, `ocr-service/`, `ingestion/`, `db/`, `frontend/`, `tests/`, `infra/` each with a `.gitkeep`
- [x] 1.2 Create `.env.example` at repo root with all keys from PROJECT.md §12 (OPENAI_API_KEY, GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_ANON_KEY, EMBEDDING_MODEL, WHATSAPP_TOKEN, WHATSAPP_PHONE_ID, EMAIL_HOST, EMAIL_USER, EMAIL_PASS, OCR_SERVICE_URL, LANGSMITH_API_KEY)
- [x] 1.3 Add `.gitignore` at root: include `.env`, `__pycache__/`, `*.pyc`, `.venv/`, `node_modules/`, `.DS_Store`
- [x] 1.4 Add root `README.md` with one-paragraph project description and quick-start steps

## 2. Supabase Setup

- [x] 2.1 Create a Supabase project via the dashboard; record `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` in `.env`
- [ ] 2.2 Run `supabase init` inside `/db/`; configure `supabase/config.toml` with the project ref
- [x] 2.3 Create migration `0001_extensions.sql`: enable `vector` extension (`CREATE EXTENSION IF NOT EXISTS vector`)

## 3. Database Schema Migrations

- [x] 3.1 Create migration `0002_core_tables.sql`: define `firms`, `users`, `clients`, `contacts` tables with all columns from PROJECT.md §3
- [x] 3.2 Create migration `0003_document_tables.sql`: define `documents`, `filings`, `checklists`, `reconciliations` tables
- [x] 3.3 Create migration `0004_output_tables.sql`: define `outputs`, `reviews`, `messages` tables
- [x] 3.4 Create migration `0005_audit_and_corpus.sql`: define `audit_events` (append-only, no UPDATE/DELETE grant) and `corpus_chunks` with `embedding vector(3072)` column
- [x] 3.5 Run `supabase db push` and verify all 13 tables appear in the Supabase dashboard

## 4. Row-Level Security Policies

- [x] 4.1 Create migration `0006_rls_policies.sql`: enable RLS on all tenant tables (`firms`, `clients`, `contacts`, `documents`, `filings`, `checklists`, `reconciliations`, `outputs`, `reviews`, `messages`, `audit_events`)
- [x] 4.2 Add RLS policy for each tenant table: `USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid)`
- [x] 4.3 Add RLS policy for `corpus_chunks`: public law (`tenant_id IS NULL`) readable by all authenticated users; private law (`tenant_id = firm_id`) scoped to firm
- [x] 4.4 Grant INSERT-only on `audit_events` to service role; revoke UPDATE and DELETE
- [x] 4.5 Verify via Supabase dashboard: RLS enabled column shows true for all tenant tables

## 5. FastAPI Backend Skeleton

- [x] 5.1 Create `/backend/app/__init__.py`, `/backend/app/main.py` — instantiate `FastAPI` app
- [x] 5.2 Create `/backend/app/config.py` — `Settings` class via `pydantic-settings`, reading all `.env` keys; startup fails fast if required key missing
- [x] 5.3 Add `GET /health` route returning `{"status": "ok"}` with HTTP 200
- [x] 5.4 Create `/backend/requirements.txt` pinning: `fastapi`, `uvicorn[standard]`, `pydantic-settings`, `supabase`, `langchain-core`, `langgraph`
- [x] 5.5 Create `/backend/Dockerfile`: Python 3.11 slim base, install requirements, run uvicorn on port 8000
- [x] 5.6 Verify: build image, run container with `.env`, hit `GET /health` → 200

## 6. OCR Service Skeleton

- [x] 6.1 Create `/ocr-service/app/__init__.py`, `/ocr-service/app/main.py` — minimal FastAPI app
- [x] 6.2 Add `GET /health` route returning `{"status": "ok"}` with HTTP 200
- [x] 6.3 Create `/ocr-service/requirements.txt` pinning: `fastapi`, `uvicorn[standard]`, `pytesseract`, `Pillow`
- [x] 6.4 Create `/ocr-service/Dockerfile`: base on `tesseractshadow/tesseract4re` (or Ubuntu + `apt-get install tesseract-ocr`), install Python deps, run uvicorn on port 8001
- [x] 6.5 Verify: build image, run container, hit `GET /health` → 200

## 7. Docker Compose Wiring

- [x] 7.1 Create `/infra/docker-compose.yml` with two services: `backend` (port 8000) and `ocr-service` (port 8001) sharing a `xaver-net` bridge network
- [x] 7.2 Configure both services with `env_file: ../.env`; set `OCR_SERVICE_URL=http://ocr-service:8001` in backend environment
- [x] 7.3 Verify: `docker compose config` exits 0; `docker compose up` starts both containers; `GET localhost:8000/health` and `GET localhost:8001/health` both return 200
- [x] 7.4 Verify backend can reach OCR service: `docker compose exec backend curl http://ocr-service:8001/health` → 200

## 8. Acceptance Check

- [x] 8.1 Run `supabase db push` from scratch against a freshly reset Supabase project — exits 0, all 13 tables present, RLS enabled on tenant tables, pgvector active
- [x] 8.2 `docker compose up` locally → `GET localhost:8000/health` returns `{"status": "ok"}` 200
- [x] 8.3 Tag commit as `phase0-complete`
