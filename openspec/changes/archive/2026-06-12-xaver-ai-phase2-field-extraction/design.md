## Context

Phase 1 delivers raw OCR text from documents stored in Supabase Storage. Phase 2 adds the first structured-extraction layer: an LLM tool that reads OCR text and returns typed invoice fields, plus a deterministic GSTIN validator that catches OCR-garbled tax IDs before they reach financial logic. Both tools will be called by the Intake and Collection agents in later phases.

The backend already has `settings.openai_api_key`, `httpx`, and `pydantic-settings` wired. OpenAI's `openai` Python SDK is not yet in `requirements.txt`.

## Goals / Non-Goals

**Goals:**
- `extract_invoice_fields(text|file_id) -> InvoiceFields` — structured LLM extraction with per-field confidence
- `validate_gstin(gstin) -> bool` — deterministic, zero-cost checksum (no LLM call)
- Acceptance route `POST /dev/extract-test` for end-to-end manual testing
- `InvoiceFields` Pydantic schema that later agents import as their input contract

**Non-Goals:**
- Saving extracted fields to the `documents` table (Phase 3 — needs Auth + RLS)
- Batch processing or async extraction
- Non-invoice document types (purchase orders, credit notes) — those come in Phase 6+

## Decisions

**D1: OpenAI structured output over prompt + JSON parse**
Use `client.beta.chat.completions.parse()` with `response_format=InvoiceFields` (OpenAI's Pydantic-native structured output). Eliminates JSON parse errors and validation repair loops at this layer. Alternative: Gemini `responseSchema` — rejected because OpenAI's Pydantic binding is simpler and consistent with the stack's reasoning-tier assignment.

**D2: `text|file_id` overload handled by the tool, not the caller**
If the caller passes a `file_id` (storage path), the tool calls `ocr_extract` internally to get text, then extracts. If it passes raw `text`, extraction runs directly. This keeps the Intake agent's code simple — it doesn't need to decide whether OCR has already happened.

**D3: Per-field confidence as `float | None` on `InvoiceFields`**
Every extracted field has a companion `*_confidence: float | None`. `None` means the field was absent in the source. This lets downstream agents gate on field-level confidence rather than document-level, which matters for partial invoices (e.g. credit notes with no SGST).

**D4: `validate_gstin` is pure Python — no LLM, no network**
GSTIN has a well-defined 15-character structure (state code + PAN + entity code + check digit per Luhn-like formula). A deterministic validator is faster, cheaper, and more reliable than asking an LLM. It runs on every GSTIN extracted by `extract_invoice_fields` automatically.

**D5: Model — `gpt-4o-mini` for extraction**
Invoice field extraction is a cheap structured-output task. `gpt-4o-mini` matches the "cheap" tier in the agent roster (§6.1). Switch to `gpt-4o` only if accuracy on complex invoices is unacceptable in testing.

## Risks / Trade-offs

**[Risk] LLM extraction accuracy varies by invoice format** → Mitigation: per-field confidence lets callers reject low-confidence fields and re-prompt or escalate. The acceptance test uses a real GST invoice to validate quality.

**[Risk] OpenAI structured output has a token overhead (~20-30%) vs plain completion** → Accepted: correctness > cost at this stage. Revisit if extraction becomes a hot path.

**[Risk] `file_id` path with spaces (e.g. "WhatsApp Image...") may cause edge-case issues in future file handling** → Mitigation: storage paths are already proven to work in Phase 1; no change needed here.

## Migration Plan

No DB changes. No breaking changes to existing routes. New route added under `/dev` prefix (already used for Phase 1 acceptance testing). Rollback = remove the route and the two tool files.
