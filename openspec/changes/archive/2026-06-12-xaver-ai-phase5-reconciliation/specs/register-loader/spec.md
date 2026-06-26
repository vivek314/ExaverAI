## ADDED Requirements

### Requirement: load_register parses Excel and CSV purchase/sales registers
The `load_register(file_id: str) -> pd.DataFrame` tool SHALL:
1. Download the file from Supabase Storage using the service-role client
2. Detect format from file extension: `.xlsx`/`.xls` → openpyxl, `.csv` → pandas CSV reader
3. Return a DataFrame with canonical columns: `gstin`, `invoice_no`, `invoice_date`, `taxable_amount`, `igst`, `cgst`, `sgst`, `total_amount`, `period` (YYYY-MM derived from invoice_date)
4. Parse all monetary columns as `Decimal` (not float)
5. Raise `ValueError` with a descriptive message if required columns are missing or unparseable

#### Scenario: Excel register parsed correctly
- **WHEN** `load_register` is called with a valid Excel file containing B2B purchase entries
- **THEN** a DataFrame is returned with all canonical columns and monetary values as Decimal

#### Scenario: Missing required column raises ValueError
- **WHEN** the uploaded file has no `gstin` column (or known alias)
- **THEN** `ValueError` is raised identifying the missing column

#### Scenario: CSV register accepted
- **WHEN** a `.csv` file is uploaded with standard GST register headers
- **THEN** `load_register` returns the same canonical column schema as for Excel

### Requirement: load_register normalises column names via alias mapping
The loader SHALL accept common real-world column name variants via an alias map (e.g. `"GSTIN of Supplier"` → `gstin`, `"Invoice Value"` → `total_amount`) so that exports from Tally, Busy, and portal downloads all parse without manual renaming.

#### Scenario: Tally-style header aliases resolved
- **WHEN** the Excel file uses Tally export headers like `"GSTIN of Supplier"` and `"Invoice Amount"`
- **THEN** the returned DataFrame has canonical column names `gstin` and `total_amount`
