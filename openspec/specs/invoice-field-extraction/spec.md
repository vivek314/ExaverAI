## ADDED Requirements

### Requirement: InvoiceFields schema captures all GST invoice fields with per-field confidence
The `InvoiceFields` Pydantic model SHALL have the following fields, all optional (to handle partial invoices): `supplier_name: str | None`, `supplier_gstin: str | None`, `invoice_number: str | None`, `invoice_date: str | None` (ISO-8601), `taxable_amount: float | None`, `cgst: float | None`, `sgst: float | None`, `igst: float | None`, `total_amount: float | None`. Each field SHALL have a companion `*_confidence: float | None` in [0.0, 1.0]. The model SHALL also carry `raw_text: str` (the OCR text it was extracted from) and `extraction_model: str` (the LLM model used).

#### Scenario: Complete invoice populates all fields
- **WHEN** `InvoiceFields` is constructed with all fields present
- **THEN** all `*_confidence` values are floats in [0.0, 1.0] and all primary fields are non-None

#### Scenario: Partial invoice leaves missing fields as None
- **WHEN** a credit note with no SGST is extracted
- **THEN** `sgst` and `sgst_confidence` are both `None`

#### Scenario: Confidence out of range raises ValidationError
- **WHEN** `InvoiceFields` is constructed with `supplier_name_confidence = 1.5`
- **THEN** a Pydantic `ValidationError` is raised

### Requirement: extract_invoice_fields extracts structured fields from OCR text or file
The `extract_invoice_fields(source: str, is_file_id: bool = False) -> InvoiceFields` tool SHALL:
1. If `is_file_id=True`, call `ocr_extract(source)` to obtain text; otherwise treat `source` as raw text.
2. Call the OpenAI chat completion API with structured output bound to `InvoiceFields` using `gpt-4o-mini`.
3. Return the validated `InvoiceFields` object.

#### Scenario: Extraction from raw text returns correct supplier GSTIN
- **WHEN** `extract_invoice_fields` is called with OCR text from a real GST invoice
- **THEN** `supplier_gstin` matches the GSTIN printed on the invoice and `supplier_gstin_confidence >= 0.85`

#### Scenario: Extraction from file_id calls OCR then extracts
- **WHEN** `extract_invoice_fields` is called with a valid `file_id` and `is_file_id=True`
- **THEN** the tool internally calls `ocr_extract` and returns a populated `InvoiceFields`

#### Scenario: Numeric fields are floats, not strings
- **WHEN** an invoice with `Total: ₹1,18,000` is extracted
- **THEN** `total_amount` is `118000.0` (float, not `"1,18,000"`)

### Requirement: extract_invoice_fields auto-validates the extracted GSTIN
After extraction, `extract_invoice_fields` SHALL call `validate_gstin` on `supplier_gstin` (if non-None). If validation fails, it SHALL set `supplier_gstin_confidence` to `0.0` — signalling to callers that the GSTIN is suspect without discarding the raw value.

#### Scenario: OCR-garbled GSTIN gets zero confidence
- **WHEN** extraction returns `supplier_gstin = "27AABCU96O3M1ZX"` (letter O instead of digit 0)
- **THEN** `validate_gstin` returns `False` and `supplier_gstin_confidence` is set to `0.0`

#### Scenario: Valid GSTIN confidence is unchanged
- **WHEN** extraction returns a correctly formatted GSTIN
- **THEN** `supplier_gstin_confidence` retains the LLM's original confidence value
