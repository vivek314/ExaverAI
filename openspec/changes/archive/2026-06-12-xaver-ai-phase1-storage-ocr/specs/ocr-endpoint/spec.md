## ADDED Requirements

### Requirement: POST /ocr accepts a file and returns OCRResult
The OCR microservice SHALL expose `POST /ocr` accepting a multipart file upload and returning a JSON body matching `OCRResult{text: str, confidence: float, blocks: list[dict]}`. `confidence` SHALL be a float in [0.0, 1.0] representing Tesseract's mean word confidence.

#### Scenario: Clean PDF returns high-confidence text
- **WHEN** a machine-generated invoice PDF is uploaded to `POST /ocr`
- **THEN** the response contains the invoice text, `confidence >= 0.85`, and HTTP 200

#### Scenario: Photo scan returns text with confidence score
- **WHEN** a JPEG photo of a handwritten or printed document is uploaded to `POST /ocr`
- **THEN** the response contains extracted text and a `confidence` value reflecting Tesseract's actual confidence (may be < 0.7)

#### Scenario: Unsupported file type returns 422
- **WHEN** a file with mime type not in `[application/pdf, image/jpeg, image/png, image/tiff]` is uploaded
- **THEN** the response is HTTP 422 with a descriptive error message

### Requirement: Preprocessing pipeline runs before Tesseract
The OCR service SHALL apply an image preprocessing pipeline to every input before passing it to Tesseract: (1) convert to grayscale, (2) deskew via projection-profile rotation, (3) adaptive threshold, (4) mild denoise (median filter). PDFs SHALL be rasterized to images at ≥200 DPI before preprocessing.

#### Scenario: Skewed image is corrected before OCR
- **WHEN** a rotated scan (up to ±15°) is uploaded
- **THEN** the returned text accuracy is higher than running Tesseract on the raw image (verified by word-count comparison in tests)

#### Scenario: PDF is rasterized before processing
- **WHEN** a multi-page PDF is uploaded
- **THEN** all pages are processed and their text is concatenated in the response

### Requirement: OCR endpoint is resilient to Tesseract errors
If Tesseract fails (crash, timeout, empty output), the endpoint SHALL return HTTP 500 with `{"error": "<reason>"}` rather than crashing the container.

#### Scenario: Tesseract internal error returns 500
- **WHEN** Tesseract fails to process an input (e.g. corrupt image data)
- **THEN** the endpoint returns HTTP 500 with a JSON error body and the container remains running
