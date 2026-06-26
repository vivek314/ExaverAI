## Context

Phase 0 produced a running skeleton: FastAPI backend on port 8000, Tesseract OCR service on port 8001 (health only), Supabase schema with all 13 tables. Phase 1 adds the first real document I/O path. Two services are involved: the OCR microservice gains a real `POST /ocr` endpoint; the backend gains two tools (`store_file`, `ocr_extract`) that the agent graph will call in Phase 7.

The acceptance check is end-to-end with a real invoice: upload → store in Supabase Storage → POST to `/ocr` → receive correct text back. No mocking.

## Goals / Non-Goals

**Goals:**
- `POST /ocr` on the OCR service: preprocessing (Pillow) → Tesseract → structured `OCRResult`
- `store_file` backend tool: upload bytes to Supabase Storage `documents` bucket, return stable path
- `ocr_extract` backend tool: call OCR service, confidence-gate, fall back to Gemini Vision
- Supabase `documents` bucket created with firm-scoped RLS
- `OCRResult` Pydantic schema shared between the tool contract and the OCR service response
- Confidence threshold configurable via `OCR_CONFIDENCE_THRESHOLD` env var (default 0.7)

**Non-Goals:**
- Agent-level wiring (Phase 7) — tools are built and tested standalone here
- `extract_invoice_fields` structured field extraction (Phase 2)
- Any LangGraph node or graph state changes
- Frontend upload UI (Phase 11)

## Decisions

**D1 — Preprocessing library: Pillow only (no OpenCV)**
Pillow covers deskew (via affine rotation from skew detection), adaptive threshold (convert to grayscale → point threshold), and mild denoise (median filter). OpenCV would be more powerful but adds a large binary dependency (~50MB) with no additional benefit for the invoice/scan inputs we expect at MVP. Revisit if accuracy proves insufficient.

**D2 — Skew detection: heuristic via projection profile**
Tesseract 4+ has internal deskew, but it's unreliable on low-quality photos. We implement a lightweight projection-profile skew estimator in Python (rotate candidate angles, find angle that maximises horizontal text run variance). This runs before Tesseract, not as a replacement for it.

**D3 — OCRResult schema lives in ocr-service; backend imports via HTTP response shape**
The OCR service owns its response schema. The backend's `OCRResult` Pydantic model is defined in `backend/app/schemas/ocr.py` and mirrors the JSON shape — no shared package needed at MVP. They stay in sync by contract (spec), not by import.

**D4 — Gemini Vision fallback triggered by confidence < threshold OR mime type = image/jpeg|png without PDF flag**
Two triggers for fallback: (a) Tesseract returns `confidence < OCR_CONFIDENCE_THRESHOLD`, or (b) the uploaded file is a phone photo (JPEG/PNG without embedded text layer). The caller passes a `hint: "photo" | "pdf" | "auto"` parameter; `auto` lets the service sniff the mime type. PDF → Tesseract first; photo → Tesseract first but expect lower confidence → faster fallback path.

**D5 — Supabase Storage bucket: `documents`, firm-scoped via RLS on metadata**
Supabase Storage RLS policies operate on the `storage.objects` table using `owner` (auth UID) or path prefix. We use path prefix: `{firm_id}/{client_id}/{filename}`. The `store_file` tool prefixes all uploads with the calling firm's ID so any Storage policy on the path prefix enforces isolation.

**D6 — `store_file` returns the storage path (string), not a UUID**
The `documents` DB table has a `storage_path` column. The tool returns the Supabase Storage path (e.g. `documents/firm-uuid/client-uuid/invoice.pdf`). The caller is responsible for inserting a `documents` row — `store_file` only handles the binary upload, not the DB record (that's `save_document_record`, Phase 7).

## Risks / Trade-offs

- **Tesseract accuracy on phone photos** → Mitigation: preprocessing + Gemini Vision fallback. Accept that some very low-quality inputs will still fail; those surface as `confidence < threshold` and get flagged for human review.
- **Gemini Vision sends client data to Google API** → Mitigation: documented in data-flow map (PROJECT.md §14); fallback is opt-in via threshold and can be disabled by setting threshold to 0.0.
- **Supabase Storage free tier limits** (1GB) → Fine for MVP/demo. Path-prefixed layout makes migration to paid tier seamless.
- **OCR service cold start** in docker-compose → backend retries the OCR call once on `ConnectionError` before propagating the error.

## Migration Plan

1. Create `documents` bucket in Supabase (via MCP or dashboard).
2. Add `POST /ocr` to OCR service; rebuild container.
3. Add `backend/app/tools/` and `backend/app/schemas/` packages; rebuild backend container.
4. Add `OCR_CONFIDENCE_THRESHOLD` and `GEMINI_API_KEY` to `.env`.
5. Run acceptance check: upload real invoice PDF → `store_file` → `ocr_extract` → correct text.
