## 1. InvoiceFields Schema

- [x] 1.1 Create `backend/app/schemas/invoice.py` — `InvoiceFields` Pydantic model with all GST invoice fields (supplier_name, supplier_gstin, invoice_number, invoice_date, taxable_amount, cgst, sgst, igst, total_amount) plus per-field `*_confidence: float | None` companions, `raw_text: str`, and `extraction_model: str`
- [x] 1.2 Add `field_validator` on all `*_confidence` fields to enforce [0.0, 1.0] range (allow `None`)

## 2. GSTIN Validator

- [x] 2.1 Create `backend/app/tools/extraction.py` with `validate_gstin(gstin: str) -> bool` — deterministic validation: normalize to uppercase, check length=15, state code 01–38, PAN format (5L+4D+1L), entity code, char 14 = Z, check digit via GSTIN Luhn-variant algorithm
- [x] 2.2 Write inline unit tests (or verify manually) against: valid GSTIN, wrong length, invalid state code, letter O instead of digit 0, wrong check digit, lowercase input

## 3. extract_invoice_fields Tool

- [x] 3.1 Add `openai>=1.0.0` to `backend/requirements.txt`
- [x] 3.2 Add `openai_extraction_model: str = "gpt-4o-mini"` field to `backend/app/config.py` Settings
- [x] 3.3 Implement `extract_invoice_fields(source: str, is_file_id: bool = False) -> InvoiceFields` in `backend/app/tools/extraction.py`:
  - If `is_file_id=True`, call `ocr_extract(source)` to get text; otherwise use `source` directly
  - Call `openai.beta.chat.completions.parse()` with `response_format=InvoiceFields` and `model=settings.openai_extraction_model`
  - Set `raw_text` and `extraction_model` on the returned object
- [x] 3.4 After extraction, call `validate_gstin(result.supplier_gstin)` if non-None; if validation fails, set `supplier_gstin_confidence = 0.0`

## 4. Acceptance Route

- [x] 4.1 Add `POST /dev/extract-test` to `backend/app/routers/dev.py` — accepts a file upload, calls `store_file` then `extract_invoice_fields` with `is_file_id=True`, returns `{file_id, fields: InvoiceFields, gstin_valid: bool}`

## 5. Rebuild and Verify

- [x] 5.1 Rebuild backend Docker image: `docker compose -f infra/docker-compose.yml build backend`
- [x] 5.2 Start the stack: `docker compose -f infra/docker-compose.yml up -d`
- [x] 5.3 Upload a real GST invoice image to `POST /dev/extract-test` — verify: `supplier_gstin` matches invoice, `supplier_gstin_confidence >= 0.85`, `total_amount` is a float, `gstin_valid` is `true`
- [x] 5.4 Test with the same invoice but with a manually corrupted GSTIN in the text — verify `gstin_valid` is `false` and `supplier_gstin_confidence = 0.0`
- [x] 5.5 Test `validate_gstin` directly with known-good and known-bad GSTINs via a quick Python script or curl to confirm all scenarios in the spec
