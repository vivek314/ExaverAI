## Why

Phase 0 gave us the skeleton — containers running, schema applied, health routes live. Phase 1 makes the system actually do something: accept a real document, store it in Supabase Storage, run Tesseract OCR on it, and return structured text. This is the first real I/O path and the foundation every other agent depends on.

## What Changes

- Implement `POST /ocr` endpoint on the OCR microservice: accepts a file, preprocesses it (deskew, threshold, denoise), runs Tesseract, returns `{text, confidence, blocks}`
- Implement `store_file` tool in the backend: uploads raw bytes to a Supabase Storage bucket, returns a `file_id` (storage path)
- Implement `ocr_extract` tool in the backend: calls the OCR microservice; if confidence is below threshold or input is a photo, falls back to Gemini Vision
- Wire a Supabase Storage bucket (`documents`) with appropriate access policies
- Add image-preprocessing step (Pillow: deskew, adaptive threshold, denoise) before Tesseract to improve accuracy on scanned/photo inputs

## Capabilities

### New Capabilities
- `supabase-storage`: Supabase Storage bucket setup and `store_file` tool — upload raw documents, get back a stable file_id/path
- `ocr-endpoint`: `POST /ocr` on the OCR microservice — preprocessing pipeline + Tesseract extraction returning structured `OCRResult`
- `ocr-extract-tool`: `ocr_extract` backend tool — calls the OCR service, validates confidence, falls back to Gemini Vision when needed

### Modified Capabilities
- `ocr-service-skeleton`: The `/health`-only skeleton now gains a real `POST /ocr` endpoint — spec-level behavior change (new required endpoint + response contract)

## Impact

- `ocr-service/`: `POST /ocr` route, preprocessing utilities, Pillow + pytesseract dependencies already in requirements
- `backend/`: new `tools/` package with `store_file` and `ocr_extract`; new `schemas/` package with `OCRResult` Pydantic model; `httpx` for calling OCR service; `google-generativeai` for Gemini Vision fallback
- Supabase: new `documents` storage bucket, bucket RLS policy (firm-scoped)
- `.env`: `OCR_CONFIDENCE_THRESHOLD` (default 0.7), `GEMINI_API_KEY` already present
- Acceptance check (PROJECT.md §13 Phase 1): upload a real invoice PDF → `store_file` returns id → `/ocr` returns correct text
