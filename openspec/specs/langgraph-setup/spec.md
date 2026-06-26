## ADDED Requirements

### Requirement: LangGraph packages installed
The backend `requirements.txt` SHALL include `langgraph` and `langgraph-checkpoint-postgres`, both pinned to exact versions verified at build time.

#### Scenario: Packages importable inside Docker container
- **WHEN** the backend Docker image is built and started
- **THEN** `import langgraph` and `import langgraph_checkpoint_postgres` succeed without ImportError

### Requirement: GraphState TypedDict
The system SHALL define `GraphState` as a `TypedDict` in `backend/app/graph/state.py`. Phase 6 fields:
- `client_id: UUID | None`
- `period: str | None`
- `register_source: str | None`
- `gstr_source: str | None`
- `gstr_type: str | None`
- `recon_result: ReconResult | None`
- `recon_narration: ReconNarration | None`
- `recon_id: UUID | None`
- `escalate: bool`
- `audit_thread_id: str | None`

All fields except `escalate` SHALL be `Optional` (default `None`). `escalate` SHALL default to `False`.

#### Scenario: Default state instantiation
- **WHEN** `GraphState()` is instantiated with no arguments
- **THEN** all optional fields are `None` and `escalate` is `False`

#### Scenario: Forward-compatible structure
- **WHEN** fields for future phases (e.g., `notice_meta`, `retrieved_law`) are added to `GraphState`
- **THEN** existing node functions that only read Phase 6 fields continue to work without modification

### Requirement: graph package init
The system SHALL create `backend/app/graph/__init__.py` and `backend/app/graph/nodes/__init__.py` as empty files to make the packages importable.

#### Scenario: Package import works
- **WHEN** `from app.graph.nodes.recon import run_recon_agent` is executed inside the Docker container
- **THEN** the import succeeds without ModuleNotFoundError

### Requirement: Postgres checkpointer available
The system SHALL provide a `get_checkpointer()` factory function in `backend/app/graph/checkpointer.py` that returns a `PostgresSaver` instance connected to the Supabase Postgres URL (`settings.supabase_db_url`). The connection string SHALL be read from `settings`, not hardcoded.

#### Scenario: Checkpointer connects to Postgres
- **WHEN** `get_checkpointer()` is called with a valid `SUPABASE_DB_URL` in env
- **THEN** it returns a connected `PostgresSaver` without error

#### Scenario: Missing DB URL raises clear error
- **WHEN** `SUPABASE_DB_URL` is not set
- **THEN** a `ValueError` is raised with a message identifying the missing config

### Requirement: SUPABASE_DB_URL config field
The `Settings` Pydantic model in `backend/app/config.py` SHALL include `supabase_db_url: str` read from the `SUPABASE_DB_URL` environment variable. This is the direct Postgres connection string (not the REST API URL) required by the LangGraph checkpointer.

#### Scenario: Config loads DB URL from env
- **WHEN** `SUPABASE_DB_URL` is set in the environment
- **THEN** `settings.supabase_db_url` equals the env value
