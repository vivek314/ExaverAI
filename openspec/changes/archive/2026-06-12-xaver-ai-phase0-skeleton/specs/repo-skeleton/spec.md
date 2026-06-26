## ADDED Requirements

### Requirement: Monorepo directory layout
The repository SHALL contain top-level directories: `/backend`, `/ocr-service`, `/ingestion`, `/db`, `/frontend`, `/tests`, `/infra`, each with a placeholder file so the structure is committed.

#### Scenario: All required directories exist
- **WHEN** the repository is cloned fresh
- **THEN** `ls` at the root shows all seven directories: `backend`, `ocr-service`, `ingestion`, `db`, `frontend`, `tests`, `infra`

### Requirement: docker-compose for local development
The repo SHALL include `/infra/docker-compose.yml` defining two services: `backend` (FastAPI) and `ocr-service` (Tesseract FastAPI microservice). Both services SHALL load secrets from a `.env` file via `env_file`.

#### Scenario: Compose file is valid
- **WHEN** `docker compose config` is run against `infra/docker-compose.yml`
- **THEN** it exits 0 and prints a valid merged config with both `backend` and `ocr-service` services

#### Scenario: Services start without errors
- **WHEN** `docker compose up` is run with a populated `.env`
- **THEN** both containers start and remain healthy (no immediate exit)

### Requirement: Environment variable template
The repo SHALL include a `.env.example` at the root listing every required environment variable from PROJECT.md §12 with placeholder values and inline comments describing each variable. The actual `.env` SHALL be gitignored.

#### Scenario: .env.example covers all required keys
- **WHEN** `.env.example` is reviewed
- **THEN** it contains: `OPENAI_API_KEY`, `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_ANON_KEY`, `EMBEDDING_MODEL`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `EMAIL_HOST`, `EMAIL_USER`, `EMAIL_PASS`, `OCR_SERVICE_URL`, `LANGSMITH_API_KEY`

#### Scenario: .env is not tracked by git
- **WHEN** `.gitignore` is inspected
- **THEN** `.env` is listed (not `.env.example`)
