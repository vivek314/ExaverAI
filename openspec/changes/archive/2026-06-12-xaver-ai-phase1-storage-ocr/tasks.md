## 1. Supabase Storage Bucket

- [x] 1.1 Create `documents` storage bucket in Supabase (private, not public) via MCP or dashboard
- [x] 1.2 Add bucket RLS policy: authenticated users can INSERT/SELECT objects whose path starts with `{their firm_id}/`
- [x] 1.3 Add `OCR_CONFIDENCE_THRESHOLD=0.7` to `.env.example` and `.env`

## 2. OCR Schemas

- [x] 2.1 Create `backend/app/schemas/__init__.py`
- [x] 2.2 Create `backend/app/schemas/ocr.py` — `OCRResult` Pydantic model with `text: str`, `confidence: float` (validator: 0.0–1.0), `blocks: list[dict]`

## 3. OCR Service — Preprocessing Utilities

- [x] 3.1 Add `pdf2image` and `pillow` (already present) to `ocr-service/requirements.txt`; add `poppler-utils` to the `ocr-service/Dockerfile` apt install step
- [x] 3.2 Create `ocr-service/app/preprocess.py` — `preprocess_image(pil_image) -> PIL.Image`: grayscale → skew-detect-and-rotate → adaptive threshold → median denoise
- [x] 3.3 Create `ocr-service/app/pdf_utils.py` — `pdf_to_images(bytes) -> list[PIL.Image]`: rasterize PDF pages at 200 DPI using `pdf2image.convert_from_bytes`

## 4. OCR Service — POST /ocr Endpoint

- [x] 4.1 Create `ocr-service/app/routers/__init__.py` and `ocr-service/app/routers/ocr.py` — `POST /ocr` route accepting `UploadFile`
- [x] 4.2 Implement OCR route logic: detect mime type → rasterize if PDF → preprocess each image → run `pytesseract.image_to_data` → compute mean confidence → concatenate text → return `OCRResult` JSON
- [x] 4.3 Handle unsupported mime types with HTTP 422; wrap Tesseract errors with HTTP 500
- [x] 4.4 Register the OCR router on the FastAPI app in `ocr-service/app/main.py`
- [x] 4.5 Rebuild OCR service Docker image and verify `POST /ocr` with a test PDF returns 200 + text

## 5. Backend — store_file Tool

- [x] 5.1 Create `backend/app/tools/__init__.py`
- [x] 5.2 Create `backend/app/tools/storage.py` — `store_file(file_bytes: bytes, metadata: dict) -> str`: validate required keys (`firm_id`, `client_id`, `filename`), build path `{firm_id}/{client_id}/{filename}`, upload to Supabase Storage `documents` bucket, return path
- [x] 5.3 Add `supabase` client initialisation in `backend/app/dependencies.py` (singleton using `settings.supabase_url` + `settings.supabase_service_key`)

## 6. Backend — ocr_extract Tool

- [x] 6.1 Create `backend/app/tools/ocr.py` — `ocr_extract(file_id: str) -> OCRResult`: download file bytes from Storage, POST to `OCR_SERVICE_URL/ocr`, parse response into `OCRResult`
- [x] 6.2 Implement retry logic: catch `httpx.ConnectError`, sleep 1s, retry once, raise `RuntimeError` on second failure
- [x] 6.3 Implement Gemini Vision fallback: if `result.confidence < settings.ocr_confidence_threshold`, call `gemini-2.0-flash` with the file bytes as an image part, return whichever result has higher confidence
- [x] 6.4 Add `google-generativeai` to `backend/requirements.txt`
- [x] 6.5 Add `ocr_confidence_threshold: float = 0.7` field to `backend/app/config.py` Settings

## 7. Backend — Acceptance Test Route (temporary)

- [x] 7.1 Create `backend/app/routers/dev.py` — `POST /dev/ocr-test` route that accepts a file upload, calls `store_file` then `ocr_extract`, and returns `{file_id, ocr_result}` — for manual acceptance testing only
- [x] 7.2 Register the dev router on the FastAPI app (guard with `if settings.env == "development"` or always-on for now)

## 8. Rebuild and Verify

- [x] 8.1 Rebuild both Docker images: `docker compose -f infra/docker-compose.yml build`
- [x] 8.2 Start the stack: `docker compose -f infra/docker-compose.yml up -d`
- [x] 8.3 Upload a real invoice PDF to `POST /dev/ocr-test` and verify: `file_id` returned, `ocr_result.text` contains invoice content, `ocr_result.confidence > 0.7`
- [x] 8.4 Test with a photo (JPEG) of an invoice — verify Gemini Vision fallback triggers if confidence is low
- [x] 8.5 Verify `store_file` error on missing metadata key raises 422 from the dev route
