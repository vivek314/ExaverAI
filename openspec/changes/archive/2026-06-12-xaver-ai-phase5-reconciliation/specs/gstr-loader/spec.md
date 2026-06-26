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

### Requirement: load_gstr handles multi-month GSTR-2B files
GSTR-2B is generated monthly but may contain invoices from prior periods (late uploads by suppliers). The loader SHALL set the `period` column to the invoice date's month (YYYY-MM), not the GSTR-2B generation month, so the reconciliation engine can detect timing differences.

#### Scenario: Prior-period invoice in current GSTR-2B
- **WHEN** a GSTR-2B for December 2023 contains a November 2023 invoice
- **THEN** that row has `period = "2023-11"` in the output DataFrame
