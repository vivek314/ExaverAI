## ADDED Requirements

### Requirement: FastAPI application entrypoint
The `/backend` directory SHALL contain a runnable FastAPI application with a main entrypoint (`main.py` or `app/main.py`) that instantiates a `FastAPI` app and registers all routers.

#### Scenario: App imports without error
- **WHEN** `python -c "from app.main import app"` is run inside the backend container
- **THEN** it exits 0 with no import errors

### Requirement: /health route returns 200
The FastAPI app SHALL expose `GET /health` returning HTTP 200 and a JSON body `{"status": "ok"}`.

#### Scenario: Health check succeeds
- **WHEN** `GET /health` is called against the running backend
- **THEN** response status is 200 and body is `{"status": "ok"}`

### Requirement: Settings loaded via pydantic-settings
All configuration SHALL be loaded from environment variables through a `Settings` class using `pydantic-settings`. The class SHALL declare fields for every variable in `.env.example`. Startup SHALL fail fast with a clear error if any required variable is missing.

#### Scenario: Missing required env var causes startup failure
- **WHEN** the backend starts without `SUPABASE_URL` set
- **THEN** the process exits with a non-zero code and a readable validation error (not a silent crash or `None` value used at runtime)

#### Scenario: Settings are accessible across the app
- **WHEN** any module imports `from app.config import settings`
- **THEN** settings fields are populated from environment variables

### Requirement: Dependency management via requirements files
The `/backend` directory SHALL contain a `requirements.txt` (or `pyproject.toml`) pinning all direct dependencies including `fastapi`, `uvicorn`, `pydantic-settings`, `supabase`, and `langchain-core`.

#### Scenario: Dependencies install cleanly
- **WHEN** `pip install -r requirements.txt` is run in a clean Python 3.11+ environment
- **THEN** all packages install without conflicts and the app starts

### Requirement: Backend runs in Docker
The `/backend` directory SHALL contain a `Dockerfile` that builds a runnable image. The image SHALL start the FastAPI app with uvicorn on port 8000.

#### Scenario: Docker image builds and health check passes
- **WHEN** the backend Docker image is built and run with a valid `.env`
- **THEN** `GET http://localhost:8000/health` returns 200
