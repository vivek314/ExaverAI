## MODIFIED Requirements

### Requirement: OCR service container scaffold
The `/ocr-service` directory SHALL contain a `Dockerfile` based on an Ubuntu 22.04 image with `tesseract-ocr`, `python3`, `python3-pip`, and `poppler-utils` (for PDF rasterization) installed, and a FastAPI app entrypoint with both `/health` and `POST /ocr` endpoints.

#### Scenario: OCR service container builds
- **WHEN** the Docker image in `/ocr-service` is built
- **THEN** it exits 0 with no build errors

#### Scenario: OCR service container starts
- **WHEN** the OCR service container is started
- **THEN** it remains running (does not crash immediately)

## ADDED Requirements

### Requirement: OCR service exposes POST /ocr
The OCR service SHALL implement `POST /ocr` accepting multipart file upload and returning `OCRResult{text, confidence, blocks}` as defined in the `ocr-endpoint` spec. This endpoint SHALL be present and functional after Phase 1 (not stubbed).

#### Scenario: POST /ocr returns structured result
- **WHEN** a valid PDF or image file is uploaded to `POST /ocr`
- **THEN** the response is HTTP 200 with JSON body containing `text`, `confidence`, and `blocks` fields

### Requirement: poppler-utils installed for PDF rasterization
The OCR service container SHALL have `poppler-utils` installed so that `pdf2image` can rasterize PDF pages to images before Tesseract processing.

#### Scenario: PDF is rasterized successfully
- **WHEN** a PDF file is uploaded to `POST /ocr`
- **THEN** each page is converted to an image and processed by Tesseract without error
