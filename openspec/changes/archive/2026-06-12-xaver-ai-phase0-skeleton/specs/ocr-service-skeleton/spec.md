## ADDED Requirements

### Requirement: OCR service container scaffold
The `/ocr-service` directory SHALL contain a `Dockerfile` based on a Tesseract-enabled image (e.g. `tesseractshadow/tesseract4re` or an Ubuntu image with `tesseract-ocr` installed) and a minimal FastAPI app entrypoint. No `/ocr` logic is required in Phase 0 — only the scaffold that Phase 1 will fill.

#### Scenario: OCR service container builds
- **WHEN** the Docker image in `/ocr-service` is built
- **THEN** it exits 0 with no build errors

#### Scenario: OCR service container starts
- **WHEN** the OCR service container is started
- **THEN** it remains running (does not crash immediately)

### Requirement: OCR service has a /health route
The OCR FastAPI skeleton SHALL expose `GET /health` returning HTTP 200 and `{"status": "ok"}`, confirming the container is alive before Phase 1 adds the real `/ocr` endpoint.

#### Scenario: OCR service health check
- **WHEN** `GET /health` is called against the running ocr-service container
- **THEN** response status is 200 and body is `{"status": "ok"}`

### Requirement: OCR service is reachable from backend container
In the docker-compose network, the backend container SHALL be able to reach the OCR service at the hostname `ocr-service` on port 8001. The `OCR_SERVICE_URL` env var SHALL default to `http://ocr-service:8001`.

#### Scenario: Backend can reach OCR service health
- **WHEN** the backend makes an HTTP GET to `$OCR_SERVICE_URL/health` from within the compose network
- **THEN** it receives a 200 response
