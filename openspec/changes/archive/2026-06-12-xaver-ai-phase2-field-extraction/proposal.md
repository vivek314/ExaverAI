## Why

Phase 1 gets raw text out of documents; Phase 2 turns that text into structured, validated data. Without field extraction, every downstream agent (Reconciliation, Intake) would have to parse invoices ad hoc — duplicating logic and introducing inconsistency. `validate_gstin` provides a cheap deterministic guard that catches OCR errors before they corrupt financial records.

## What Changes

- Add `InvoiceFields` Pydantic schema with per-field confidence
- Implement `extract_invoice_fields(text|file_id) -> InvoiceFields` tool using OpenAI structured output
- Implement `validate_gstin(gstin) -> bool` deterministic checksum tool (no LLM)
- Expose both tools via `POST /dev/extract-test` acceptance route
- Gemini Vision fallback already built in Phase 1 (`ocr_extract`) — Phase 2 wires extraction on top of OCR output

## Capabilities

### New Capabilities
- `invoice-field-extraction`: LLM structured extraction of supplier name, GSTIN, invoice number, date, taxable amount, CGST/SGST/IGST, total — with per-field confidence scores
- `gstin-validation`: Deterministic GSTIN format + checksum validation (15-char alphanumeric, state code, PAN, entity code, check digit)

### Modified Capabilities
- `ocr-extract-tool`: `ocr_extract` return value (`OCRResult.text`) is now consumed by `extract_invoice_fields` — no spec-level requirement change, implementation only

## Impact

- New file: `backend/app/schemas/invoice.py` — `InvoiceFields` Pydantic model
- New file: `backend/app/tools/extraction.py` — `extract_invoice_fields`, `validate_gstin`
- Updated: `backend/app/routers/dev.py` — add `POST /dev/extract-test` route
- Updated: `backend/requirements.txt` — `openai` package (if not already present)
- No DB changes; no OCR service changes
