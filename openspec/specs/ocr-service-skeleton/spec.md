### Requirement: OCR service container scaffold
The `/ocr-service` directory SHALL contain a `Dockerfile` based on an Ubuntu 22.04 image with `tesseract-ocr`, `python3`, `python3-pip`, and `poppler-utils` (for PDF rasterization) installed, and a FastAPI app entrypoint with both `/health` and `POST /ocr` endpoints.

#### Scenario: OCR service container builds
- **WHEN** the Docker image in `/ocr-service` is built
- **THEN** it exits 0 with no build errors

#### Scenario: OCR service container starts
- **WHEN** the OCR service container is started
- **THEN** it remains running (does not crash immediately)

### Requirement: OCR service has a /health route
The OCR FastAPI skeleton SHALL expose `GET /health` returning HTTP 200 and `{"status": "ok"}`, confirming the container is alive.

#### Scenario: OCR service health check
- **WHEN** `GET /health` is called against the running ocr-service container
- **THEN** response status is 200 and body is `{"status": "ok"}`

### Requirement: OCR service is reachable from backend container
In the docker-compose network, the backend container SHALL be able to reach the OCR service at the hostname `ocr-service` on port 8001. The `OCR_SERVICE_URL` env var SHALL default to `http://ocr-service:8001`.

#### Scenario: Backend can reach OCR service health
- **WHEN** the backend makes an HTTP GET to `$OCR_SERVICE_URL/health` from within the compose network
- **THEN** it receives a 200 response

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
