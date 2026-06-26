## Context

Xaver.ai is a greenfield project — no existing codebase. Phase 0 establishes the skeleton every subsequent phase builds into. The stack is locked (PROJECT.md §2): LangGraph + FastAPI backend, Supabase Postgres + pgvector + Storage + Auth, Tesseract OCR as a sidecar microservice, React frontend. Docker-compose is the local dev environment; production targets container deployment.

The acceptance check for this phase (PROJECT.md §13, Phase 0): migrations apply cleanly against a real Supabase project; RLS policies are present and enforced; `/health` returns 200.

## Goals / Non-Goals

**Goals:**
- Monorepo structure that all future phases populate without restructuring
- Supabase migrations for all canonical tables (§3 data model), pgvector extension, and RLS policies
- FastAPI app skeleton: entrypoint, settings (pydantic-settings + `.env`), `/health` route
- Tesseract OCR container scaffolded (no logic — Phase 1 adds the `/ocr` endpoint)
- `docker-compose.yml` for local dev (backend + ocr-service containers, Supabase via hosted project)
- `.env.example` for all secrets listed in PROJECT.md §12

**Non-Goals:**
- No agent logic, LLM calls, or tool implementations in this phase
- No frontend scaffolding (Phase 11)
- No corpus ingestion, embeddings, or RAG (Phase 4)
- No WhatsApp/email integration (Phase 8)

## Decisions

**D1 — Supabase hosted vs. local Docker for Postgres**
Use the hosted Supabase project (real cloud instance) from day one. Supabase CLI applies migrations via `supabase db push`. Local `supabase start` is available for fast iteration but the acceptance check runs against the real project. Rationale: RLS enforcement differences between local and hosted have burned teams before; validate against the real environment early.

**D2 — Migration tooling: Supabase CLI migrations**
All SQL lives in `/db/migrations/` as numbered files (`0001_initial_schema.sql`, `0002_rls_policies.sql`, etc.) applied via `supabase db push`. No ORM migration tool (Alembic etc.) in this phase — Supabase CLI is the canonical migration runner for this stack.

**D3 — Settings via pydantic-settings**
FastAPI app reads all config from environment variables via a `Settings` class (pydantic-settings). A single `.env` file (gitignored) + `.env.example` (committed). No config files, no hardcoded values.

**D4 — Docker-compose scope**
`docker-compose.yml` covers: `backend` (FastAPI) and `ocr-service` (Tesseract FastAPI). Supabase is the hosted cloud project — not a local Postgres container — so no Postgres/Supabase container in compose. Compose uses `env_file: .env` for secrets.

**D5 — pgvector extension**
Enabled via migration SQL (`CREATE EXTENSION IF NOT EXISTS vector`). The `corpus_chunks` table includes the `embedding vector(3072)` column from the start so Phase 4 has no schema changes to make.

**D6 — RLS policy pattern**
Every tenant table gets a policy: `USING (firm_id = (auth.jwt() ->> 'firm_id')::uuid)`. `corpus_chunks` with `tenant_id IS NULL` is world-readable; `tenant_id = firm_id` rows are firm-scoped. The `audit_events` table has INSERT-only granted to the service role; no UPDATE/DELETE.

## Risks / Trade-offs

- **Supabase free tier limits** — hosted Supabase free tier has connection and storage limits; fine for dev/demo but verify before pilot. Mitigation: document in README, upgrade path is a paid plan with no schema changes.
- **Migration drift** — if developers apply ad-hoc SQL to the hosted project outside the migration files, the migration history diverges. Mitigation: enforce the rule that all schema changes go through migration files; the acceptance check re-runs `supabase db push` from scratch against a fresh project.
- **RLS requires Supabase Auth JWT** — RLS policies reference `auth.jwt()`, so testing RLS requires real Supabase Auth tokens (not just a Postgres connection). Mitigation: the acceptance test for Phase 3 (not Phase 0) uses real Auth tokens; Phase 0 only verifies that migrations apply and policies exist (`\dp` in psql).

## Migration Plan

1. Create Supabase project (hosted), note `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`.
2. Run `supabase init` in `/db/`, configure `supabase/config.toml` with the project ref.
3. Author migration files, run `supabase db push`.
4. Verify via Supabase dashboard: all tables present, RLS enabled, pgvector extension active.
5. Start `docker-compose up` locally, hit `http://localhost:8000/health` → 200.
6. Phase 0 done; tag the commit.
