## Context

Phase 5 delivered a fully tested, deterministic reconciliation engine (`reconcile()`, `load_register()`, `load_gstr()`, `save_reconciliation()`) with a Docker acceptance check. Phase 6 wraps those tools inside the project's first LangGraph agent node, establishing the agent contract pattern (Pydantic I/O, structured-output enforcement, validation/repair) that Phases 7–11 will reuse.

The backend already runs FastAPI with Supabase. LangGraph nodes plug in as Python callables; the checkpointer writes to Postgres, which we already have.

## Goals / Non-Goals

**Goals:**
- Install LangGraph and langgraph-checkpoint-postgres; add migration for checkpointer tables.
- Define `GraphState` TypedDict (shared blackboard for all future agents).
- Implement the Reconciliation agent node as a typed, tool-calling function.
- Enforce the validation/repair loop for LLM-generated `ReconNarration` output.
- Write `POST /dev/agent-recon-test` that drives the node end-to-end and asserts schema-validity.

**Non-Goals:**
- Building a multi-node graph (that is Phase 7).
- Connecting the agent to any UI or review queue (Phase 7+).
- Other agent nodes (Intake, Research, Drafting) — those come later.
- Human-in-the-loop `interrupt` wiring (Phase 7).

## Decisions

### D1 — Agent node as a plain Python function, not a compiled graph

The Reconciliation agent in Phase 6 is a single node. Compiling it into a `StateGraph` with a checkpointer is overkill for a single-node acceptance test. Instead, the node is implemented as a typed function `run_recon_agent(state: GraphState) -> dict` that can be dropped directly into a graph in Phase 7 with `graph.add_node("reconciliation", run_recon_agent)`.

Alternative: compile a minimal one-node graph now. Rejected — premature; adds setup complexity (entrypoint, edges, compile call) for no test value. The node function IS the unit under test; the graph glue comes in Phase 7.

### D2 — LLM narration is optional; the deterministic result is never touched by the LLM

`ReconResult` is produced entirely by `reconcile()`. The LLM's sole job is to produce a plain-English `ReconNarration` (one sentence per mismatch category + an overall summary) to populate `ReconAgentOutput.narration`. If the LLM fails validation twice, the narration field is set to `None` and `escalate=True` is set; the `ReconResult` is still valid and saved. The LLM can never alter a number.

Alternative: fail the whole agent if narration fails. Rejected — narration failure must not prevent the reconciliation result from being persisted (the downstream review queue needs the numbers regardless).

### D3 — Structured output via OpenAI JSON schema mode

`ReconNarration` is requested using OpenAI's `response_format={"type": "json_schema", ...}` (or `parse()` with Pydantic) on `gpt-4o-mini`. Validation is done by Pydantic's model validator. On failure: re-prompt with the validator error message (one retry). If still invalid: `escalate=True`, `narration=None`.

Alternative: Gemini structured output. Rejected for Phase 6 — keep the first agent simple; OpenAI is already proven in Phase 2.

### D4 — Checkpointer migration is a separate SQL file

The LangGraph Postgres checkpointer requires three tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`). These are standard LangGraph schema; the migration creates them verbatim from the langgraph-checkpoint-postgres source. Numbered `0012_langgraph_checkpointer.sql`.

### D5 — `GraphState` defined in `backend/app/graph/state.py`

All future agent nodes share this TypedDict. Phase 6 only populates the fields needed by the Reconciliation node; other fields default to `None`. This keeps `state.py` stable as a forward-declared contract, not a growing blob.

Key fields added for Phase 6:
- `client_id: UUID | None`
- `period: str | None`
- `register_source: str | None` (file path or Supabase storage key)
- `gstr_source: str | None`
- `recon_result: ReconResult | None`
- `recon_narration: ReconNarration | None`
- `escalate: bool` (default False)
- `audit_thread_id: str | None`

## Risks / Trade-offs

- **LangGraph API churn** → Pin `langgraph` and `langgraph-checkpoint-postgres` to exact versions in `requirements.txt`; verify API shape at install time against live docs before coding.
- **OpenAI structured output schema limits** → `ReconNarration` must be a flat schema (no `$ref`, no recursive models) to work with `strict: true`. Keep it simple: `summary: str`, `category_notes: dict[str, str]`.
- **Checkpointer tables already exist** → Migration is idempotent (`CREATE TABLE IF NOT EXISTS`).
- **Dev test endpoint returns pass/fail** → Same pattern as `POST /dev/recon-test`; if narration validation is deliberately broken for the test, the endpoint should still pass because `escalate=True` + valid `ReconResult` is an acceptable outcome.

## Migration Plan

1. Apply `0012_langgraph_checkpointer.sql` to Supabase (or run locally via `supabase db push`).
2. Docker rebuild includes new `requirements.txt` packages.
3. `POST /dev/agent-recon-test` is the acceptance gate.
4. Rollback: drop `checkpoints`, `checkpoint_blobs`, `checkpoint_writes` tables (no data loss — they are ephemeral run state).

## Open Questions

- LangGraph checkpointer exact table schema: confirm from `langgraph-checkpoint-postgres` source at build time (do not hardcode from memory).
- `gpt-4o-mini` structured output with `strict: true`: verify `response_format` API shape at build time; the `parse()` method on the beta client may differ.
