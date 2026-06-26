## ADDED Requirements

### Requirement: ReconAgentInput schema
The system SHALL define a `ReconAgentInput` Pydantic model with fields: `client_id: UUID`, `period: str` (YYYY-MM), `register_source: str` (file path or Supabase storage key), `gstr_source: str`, `gstr_type: str` (default `"2B"`).

#### Scenario: Valid input accepted
- **WHEN** `ReconAgentInput` is instantiated with a valid UUID, period, and source strings
- **THEN** the model validates without error

#### Scenario: Invalid period rejected
- **WHEN** `ReconAgentInput` is instantiated with `period="Nov-2023"` (wrong format)
- **THEN** a `ValidationError` is raised

### Requirement: ReconNarration schema
The system SHALL define a `ReconNarration` Pydantic model with fields: `summary: str` (1–3 sentence plain-English overview), `category_notes: dict[str, str]` (keyed by MatchType value, e.g. `"MISMATCHED"`, `"MISSING_IN_GSTR"`; value is one sentence explanation). Both fields are required.

#### Scenario: Flat schema for structured-output compatibility
- **WHEN** `ReconNarration.model_json_schema()` is inspected
- **THEN** there are no `$ref` entries (schema is fully inline, compatible with OpenAI `strict: true`)

### Requirement: ReconAgentOutput schema
The system SHALL define a `ReconAgentOutput` Pydantic model with fields: `recon_result: ReconResult`, `recon_id: UUID`, `narration: ReconNarration | None`, `escalate: bool` (False = narration validated; True = narration failed and human review needed).

#### Scenario: Valid output with narration
- **WHEN** the agent completes without narration failure
- **THEN** `escalate` is `False` and `narration` is a validated `ReconNarration`

#### Scenario: Escalated output on narration failure
- **WHEN** the LLM fails to produce a valid `ReconNarration` after one repair attempt
- **THEN** `escalate` is `True` and `narration` is `None`
- **THEN** `recon_result` is still a fully populated `ReconResult` (the deterministic result is unaffected)

### Requirement: Reconciliation agent node function
The system SHALL implement `run_recon_agent(state: GraphState) -> dict` in `backend/app/graph/nodes/recon.py`. The function SHALL:
1. Extract `client_id`, `period`, `register_source`, `gstr_source`, `gstr_type` from `state`.
2. Call `load_register(register_source)` → `register_df`.
3. Call `load_gstr(gstr_source, gstr_type)` → `gstr_df`.
4. Call `reconcile(register_df, gstr_df, client_id, period, gstr_type)` → `recon_result`.
5. Call `save_reconciliation(recon_result)` → `recon_id`.
6. Call LLM with `ReconNarration` structured-output schema → validate → if invalid, one repair attempt.
7. Return a dict with keys `recon_result`, `recon_id`, `recon_narration`, `escalate` for `GraphState` update.

#### Scenario: Happy path returns schema-valid output
- **WHEN** `run_recon_agent` is called with valid register and GSTR fixture sources
- **THEN** the returned dict contains a `recon_result` that is a valid `ReconResult`
- **THEN** `escalate` is `False` and `recon_narration` is a valid `ReconNarration`

#### Scenario: Deterministic result survives narration failure
- **WHEN** the LLM returns syntactically invalid JSON for `ReconNarration` on both attempts
- **THEN** the returned dict still contains a fully populated `recon_result`
- **THEN** `escalate` is `True` and `recon_narration` is `None`

### Requirement: Validation/repair loop
The agent node SHALL enforce structured output as follows: call LLM with structured-output mode bound to `ReconNarration` schema → validate with Pydantic. If validation fails: re-prompt once with the validator error appended to the system message. If still invalid after the second call: set `escalate=True`, `narration=None`. The agent SHALL NOT pass a malformed narration downstream.

#### Scenario: First-attempt validation success
- **WHEN** the LLM returns a valid `ReconNarration` JSON on the first call
- **THEN** no repair attempt is made and `escalate` is `False`

#### Scenario: Repair on first failure
- **WHEN** the first LLM call returns invalid JSON, but the second call (with error feedback) returns valid JSON
- **THEN** `escalate` is `False` and the valid narration is used

#### Scenario: Escalate after two failures
- **WHEN** both LLM calls return invalid JSON
- **THEN** `escalate` is `True` and `narration` is `None`

### Requirement: Dev test endpoint
The system SHALL expose `POST /dev/agent-recon-test` that invokes `run_recon_agent` with the Phase 5 fixture files and returns `{"pass": bool, "escalate": bool, "recon_id": str, "diff": {...}}`. The endpoint SHALL assert that `recon_result` equals the Phase 5 `expected_result.json` (same comparison logic as `/dev/recon-test`).

#### Scenario: Passing acceptance check
- **WHEN** `POST /dev/agent-recon-test` is called on a running backend with valid env
- **THEN** `{"pass": true}` is returned
- **THEN** `escalate` reflects whether the LLM narration validated

#### Scenario: Schema-invalid result fails the check
- **WHEN** the reconciliation engine returns a result that does not match `expected_result.json`
- **THEN** `{"pass": false, "diff": {...}}` is returned with the mismatch details
