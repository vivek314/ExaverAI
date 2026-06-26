## 1. Dependencies and config

- [x] 1.1 Add `langgraph` and `langgraph-checkpoint-postgres` (exact pinned versions) to `backend/requirements.txt`
- [x] 1.2 Add `supabase_db_url: str` field to `Settings` in `backend/app/config.py`, read from `SUPABASE_DB_URL` env var
- [x] 1.3 Add `SUPABASE_DB_URL=` placeholder to `infra/.env.example` (or equivalent env template)

## 2. Supabase migration

- [x] 2.1 Inspect `langgraph-checkpoint-postgres` package source to get the exact checkpointer table DDL
- [x] 2.2 Create `db/migrations/0012_langgraph_checkpointer.sql` with `CREATE TABLE IF NOT EXISTS` for `checkpoints`, `checkpoint_blobs`, `checkpoint_writes`
- [x] 2.3 Apply migration to Supabase and verify all three tables exist

## 3. Graph package scaffold

- [x] 3.1 Create `backend/app/graph/__init__.py` (empty)
- [x] 3.2 Create `backend/app/graph/nodes/__init__.py` (empty)
- [x] 3.3 Create `backend/app/graph/state.py` with `GraphState` TypedDict (all Phase 6 fields; `escalate` defaults to `False`)
- [x] 3.4 Create `backend/app/graph/checkpointer.py` with `get_checkpointer()` returning `PostgresSaver` from `settings.supabase_db_url`

## 4. Agent schemas

- [x] 4.1 Create `backend/app/schemas/recon_agent.py` with `ReconAgentInput` Pydantic model (client_id, period validator, register_source, gstr_source, gstr_type)
- [x] 4.2 Add `ReconNarration` to `backend/app/schemas/recon_agent.py` — flat schema (`summary: str`, `category_notes: dict[str, str]`), no `$ref` entries
- [x] 4.3 Add `ReconAgentOutput` to `backend/app/schemas/recon_agent.py` (recon_result, recon_id, narration, escalate)

## 5. Reconciliation agent node

- [x] 5.1 Create `backend/app/graph/nodes/recon.py` with `run_recon_agent(state: GraphState) -> dict`
- [x] 5.2 Implement the deterministic pipeline inside the node: `load_register` → `load_gstr` → `reconcile` → `save_reconciliation`
- [x] 5.3 Implement LLM narration call using OpenAI structured-output mode bound to `ReconNarration` schema (verify API shape at build time)
- [x] 5.4 Implement validation/repair loop: validate → on failure re-prompt once with error message → on second failure set `escalate=True`, `narration=None`
- [x] 5.5 Return dict with `recon_result`, `recon_id`, `recon_narration`, `escalate` for `GraphState` update

## 6. Dev test endpoint

- [x] 6.1 Add `POST /dev/agent-recon-test` to `backend/app/routers/dev.py`; populate a `GraphState` from Phase 5 fixtures, call `run_recon_agent`, return `{"pass": bool, "escalate": bool, "recon_id": str, "diff": {}}`
- [x] 6.2 Reuse the Phase 5 row-comparison logic to assert `recon_result` matches `expected_result.json`

## 7. Docker rebuild and acceptance check

- [x] 7.1 Rebuild Docker image: `docker compose build backend`
- [x] 7.2 Force-recreate container: `docker compose up -d --force-recreate backend`
- [x] 7.3 Call `POST /dev/agent-recon-test` and confirm `{"pass": true}` is returned
