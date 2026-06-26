## Why

Xaver.ai needs a working skeleton before any feature can be built — repo structure, Supabase project with migrations + RLS, docker-compose wiring, and a FastAPI health route. Without this Phase 0 foundation, every subsequent phase (OCR, RAG, agents) has nowhere to land.

## What Changes

- Initialize the monorepo layout (`/backend`, `/ocr-service`, `/ingestion`, `/db`, `/frontend`, `/tests`, `/infra`)
- Provision Supabase project: all tables from the data model, RLS policies, and pgvector extension
- `docker-compose.yml` for local development: FastAPI backend + Tesseract OCR microservice containers
- FastAPI app skeleton with `/health` route and environment-variable config loading
- `.env.example` covering all required secrets (§12 of PROJECT.md)
- Supabase migration files (SQL) for all canonical tables and RLS rules

## Capabilities

### New Capabilities
- `repo-skeleton`: Monorepo directory structure, docker-compose, and environment config
- `supabase-schema`: All canonical tables, pgvector extension, and RLS policies as versioned migrations
- `fastapi-skeleton`: FastAPI app entrypoint, `/health` route, settings loader via pydantic-settings
- `ocr-service-skeleton`: Tesseract FastAPI microservice container scaffolding (no logic yet — that's Phase 1)

### Modified Capabilities
<!-- none — greenfield project -->

## Impact

- Establishes the repo structure all future phases build into
- Supabase migrations must apply cleanly against a real Supabase project (acceptance check: migrations apply; RLS policies present; `/health` 200)
- No external API calls yet; OpenAI/Gemini keys are in `.env.example` but not called in this phase
