## ADDED Requirements

### Requirement: load_gstr parses GSTR-2B JSON and GSTR-3B Excel exports
The `load_gstr(file_id: str, gstr_type: str) -> pd.DataFrame` tool SHALL:
1. Download the file from Supabase Storage
2. For `gstr_type="2B"`: parse the GSTN portal JSON format, extracting the `b2b` (B2B invoices) section; each invoice entry becomes one row
3. For `gstr_type="3B"`: parse the Excel export, extracting Table 4 (eligible ITC) summary rows
4. Return a DataFrame with canonical columns: `gstin`, `invoice_no`, `invoice_date`, `taxable_amount`, `igst`, `cgst`, `sgst`, `total_amount`, `period` (YYYY-MM), `gstr_type`
5. Parse all monetary columns as `Decimal`
6. Raise `ValueError` with a descriptive message if the file structure is unrecognised

#### Scenario: GSTR-2B JSON parsed correctly
- **WHEN** `load_gstr` is called with a GSTR-2B JSON file and `gstr_type="2B"`
- **THEN** a DataFrame is returned where each row is one B2B supplier invoice with canonical columns

#### Scenario: GSTR-3B Excel parsed correctly
- **WHEN** `load_gstr` is called with a GSTR-3B Excel file and `gstr_type="3B"`
- **THEN** a DataFrame is returned with ITC summary rows

#### Scenario: Unrecognised file structure raises ValueError
- **WHEN** the JSON file does not contain the expected `b2b` key
- **THEN** `ValueError` is raised describing the structural expectation

### Requirement: load_gstr sets period from GSTR-2B filing period (fp), not invoice date
GSTR-2B is generated monthly. The `fp` field in the JSON header indicates the generation month. The loader SHALL assign `period = fp_month (YYYY-MM)` to all entries in that filing section, NOT the invoice date month. This enables the reconciliation engine to detect timing differences: an invoice that appears in the November register but only in the December GSTR-2B will have `period = "2023-12"` in the GSTR DataFrame, triggering TIMING_DIFFERENCE classification.

To handle multi-period exports, the fixture format uses `{"filings": [{"fp": "MMYYYY", "b2b": [...]}]}` allowing a single file to contain entries from multiple generation months.

#### Scenario: GSTR-2B period is set from fp (filing month), not invoice date
- **WHEN** a GSTR-2B for December 2023 (fp="122023") contains a November 2023 invoice
- **THEN** that row has `period = "2023-12"` (the filing month), NOT "2023-11" (the invoice date month)

#### Scenario: Multi-period filings file parsed correctly
- **WHEN** a JSON file contains `{"filings": [{"fp": "112023", "b2b": [...]}, {"fp": "122023", "b2b": [...]}]}`
- **THEN** entries from the first section get period "2023-11" and entries from the second get "2023-12"
