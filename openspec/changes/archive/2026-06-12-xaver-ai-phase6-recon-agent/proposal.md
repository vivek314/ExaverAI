## Why

Phase 5 built a tested, deterministic reconciliation engine. Phase 6 wraps it inside the project's first LangGraph agent node — establishing the agent contract pattern (Pydantic I/O, structured-output enforcement, validation/repair loop) that every subsequent agent will reuse. Without this phase the reconciliation engine is a standalone tool with no orchestration, no audit trail, and no pathway to the flagship end-to-end flow (Phase 7).

## What Changes

- Install and wire LangGraph (+ langgraph-checkpoint-postgres) into the FastAPI backend.
- Define `GraphState` — the shared blackboard TypedDict all future agents will read/write.
- Implement the **Reconciliation agent node**: calls `load_register`, `load_gstr`, `reconcile`, `save_reconciliation` deterministically, then calls a cheap LLM to produce a structured `ReconNarration` (cause summary in plain English).
- Enforce the Pydantic output contract: validate narration → one repair attempt on failure → escalate to human if still invalid.
- Add a `POST /dev/agent-recon-test` endpoint to drive the agent node end-to-end with the Phase 5 fixtures and assert a schema-valid `ReconAgentOutput` is returned.
- Add migration for the LangGraph Postgres checkpointer tables.

## Capabilities

### New Capabilities

- `recon-agent`: Reconciliation LangGraph node — Pydantic I/O schema (`ReconAgentInput`, `ReconNarration`, `ReconAgentOutput`), tool calls, structured-output enforcement, validation/repair loop, audit log call.
- `langgraph-setup`: LangGraph wiring — `GraphState` TypedDict, Postgres checkpointer, dependency injection, package additions.

### Modified Capabilities

- `supabase-schema`: Add LangGraph checkpointer tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`) required by `langgraph-checkpoint-postgres`.

## Impact

- **`backend/requirements.txt`**: add `langgraph`, `langgraph-checkpoint-postgres`.
- **`backend/app/graph/`** (new package): `state.py` (GraphState), `nodes/recon.py` (agent node).
- **`backend/app/schemas/recon_agent.py`** (new): `ReconAgentInput`, `ReconNarration`, `ReconAgentOutput`.
- **`backend/app/routers/dev.py`**: new `POST /dev/agent-recon-test` route.
- **`db/migrations/0012_langgraph_checkpointer.sql`** (new): checkpointer tables.
- No changes to existing reconciliation tools, schemas, or routes.
