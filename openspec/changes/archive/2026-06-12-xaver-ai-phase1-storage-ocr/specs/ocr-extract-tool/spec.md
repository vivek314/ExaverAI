## ADDED Requirements

### Requirement: ocr_extract calls the OCR service and returns OCRResult
The `ocr_extract(file_id) -> OCRResult` backend tool SHALL retrieve the file bytes from Supabase Storage using `file_id` (the storage path), POST them to `OCR_SERVICE_URL/ocr`, and return the validated `OCRResult` Pydantic model.

#### Scenario: Successful OCR returns validated result
- **WHEN** `ocr_extract` is called with a valid `file_id` pointing to an existing file in Storage
- **THEN** it returns an `OCRResult` with non-empty `text` and a `confidence` float

#### Scenario: File not found raises FileNotFoundError
- **WHEN** `ocr_extract` is called with a `file_id` that does not exist in Storage
- **THEN** a `FileNotFoundError` is raised

### Requirement: ocr_extract falls back to Gemini Vision on low confidence
If the OCR service returns `confidence < OCR_CONFIDENCE_THRESHOLD` (env var, default 0.7), `ocr_extract` SHALL make a second attempt using the Gemini Vision API and return whichever result has higher confidence.

#### Scenario: Low-confidence result triggers Gemini fallback
- **WHEN** the OCR service returns `confidence = 0.4` and threshold is 0.7
- **THEN** `ocr_extract` calls Gemini Vision with the same file bytes and returns the Gemini result

#### Scenario: Gemini fallback is skipped when confidence is sufficient
- **WHEN** the OCR service returns `confidence = 0.9` and threshold is 0.7
- **THEN** `ocr_extract` returns the Tesseract result without calling Gemini

### Requirement: ocr_extract retries once on OCR service connection error
If the OCR service is temporarily unreachable (`httpx.ConnectError`), `ocr_extract` SHALL retry the request once after a 1-second delay before raising the error.

#### Scenario: Single retry on connection failure
- **WHEN** the first POST to the OCR service raises `ConnectError` and the second succeeds
- **THEN** `ocr_extract` returns the successful result without surfacing the error

#### Scenario: Two consecutive failures propagate the error
- **WHEN** both the initial request and the retry to the OCR service fail
- **THEN** `ocr_extract` raises `RuntimeError` with the connection error message

### Requirement: OCRResult is a validated Pydantic model
The `OCRResult` schema SHALL be defined in `backend/app/schemas/ocr.py` with fields: `text: str`, `confidence: float` (0.0–1.0), `blocks: list[dict]`. Instantiation with `confidence` outside [0.0, 1.0] SHALL raise a `ValidationError`.

#### Scenario: Invalid confidence raises ValidationError
- **WHEN** an `OCRResult` is constructed with `confidence = 1.5`
- **THEN** a Pydantic `ValidationError` is raised
