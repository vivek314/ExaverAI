## ADDED Requirements

### Requirement: ReconResult Pydantic schema is the typed output contract
The `ReconResult` Pydantic model SHALL have:
- `client_id: UUID`
- `period: str` (YYYY-MM)
- `gstr_type: str` ("2B" or "3B")
- `summary: ReconSummary` — totals: `total_invoices_register`, `total_invoices_gstr`, `matched`, `matched_fuzzy`, `mismatched`, `timing_difference`, `missing_in_register`, `missing_in_gstr`, `rcm`
- `rows: list[ReconRow]` — one entry per unique invoice across both datasets
- `total_taxable_register: Decimal`, `total_taxable_gstr: Decimal`, `total_taxable_diff: Decimal`
- `arithmetic_check: bool` — True if `matched_taxable + mismatched_taxable + missing_taxable == total_taxable_register` (sanity check)

Each `ReconRow` SHALL have: `gstin`, `invoice_no`, `invoice_date`, `period`, `match_type` (enum), `register_amount: Decimal | None`, `gstr_amount: Decimal | None`, `diff: Decimal`, `cause: str`

#### Scenario: ReconResult validates required fields
- **WHEN** a `ReconResult` is constructed without `client_id`
- **THEN** a Pydantic `ValidationError` is raised

#### Scenario: Decimal serialises as string in JSON
- **WHEN** `ReconResult.model_dump(mode="json")` is called
- **THEN** all Decimal fields appear as strings (not floats) in the output dict

### Requirement: reconcile performs deterministic invoice matching with cause classification
The `reconcile(register_df, gstr_df, client_id, period, gstr_type) -> ReconResult` tool SHALL:
1. Normalise invoice numbers: strip non-alphanumeric, uppercase, strip leading zeros from numeric suffix
2. Build match key: `(gstin, normalised_inv_no, period_month)`
3. Exact-key match first; rows matching on all three keys → `MATCHED`
4. For unmatched register rows: attempt fuzzy amount match (±1% or ₹500 hard cap, configurable) against GSTR rows with same GSTIN → `MATCHED_FUZZY`
5. Remaining unmatched register rows: check if present in GSTR for period N±1 → `TIMING_DIFFERENCE`; else → `MISSING_IN_GSTR`
6. Remaining unmatched GSTR rows: check register for period N±1 → `TIMING_DIFFERENCE`; else → `MISSING_IN_REGISTER`
7. Rows in register with `igst=0, cgst=0, sgst=0` and GSTIN pattern `00AAAA...` → `RCM` (reverse charge; no GSTR-2B entry expected)
8. Amount difference ≠ 0 on matched rows → `MISMATCHED`
9. All monetary totals computed in `Decimal`; no float arithmetic
10. Set `arithmetic_check = True` if the totals are internally consistent

#### Scenario: Exact match identified correctly
- **WHEN** register and GSTR both contain invoice `INV001` from GSTIN `29AAPFU0939F1ZV` for ₹10,000
- **THEN** that row has `match_type = "MATCHED"` and `diff = Decimal("0")`

#### Scenario: Normalised invoice number match
- **WHEN** register has `"INV/2023-24/001"` and GSTR has `"INV202324001"` from the same GSTIN and amount
- **THEN** they are matched as `MATCHED` after normalisation

#### Scenario: Timing difference detected
- **WHEN** a register entry for November is found in the GSTR-2B for December (N+1)
- **THEN** both rows are classified `TIMING_DIFFERENCE` with the correct period noted in `cause`

#### Scenario: Amount mismatch classified correctly
- **WHEN** register shows ₹10,000 but GSTR shows ₹9,500 for the same invoice key
- **THEN** that row has `match_type = "MISMATCHED"` and `diff = Decimal("-500")`

#### Scenario: Missing in GSTR classified
- **WHEN** a register invoice has no matching entry in GSTR-2B
- **THEN** `match_type = "MISSING_IN_GSTR"` and `gstr_amount = None`

#### Scenario: Arithmetic check passes on clean dataset
- **WHEN** all rows in a test dataset are correctly classified
- **THEN** `ReconResult.arithmetic_check = True`

#### Scenario: reconcile never calls an LLM
- **WHEN** `reconcile` is executed
- **THEN** no OpenAI or Gemini API call is made (fully deterministic pandas logic)

### Requirement: reconcile tolerance is configurable via environment variables
The fuzzy-match tolerance SHALL be read from `settings.recon_fuzzy_tolerance_pct` (default `1.0`) and `settings.recon_fuzzy_hard_cap_inr` (default `500`). Changing these values SHALL affect matching without code changes.

#### Scenario: Zero tolerance disables fuzzy matching
- **WHEN** `RECON_FUZZY_TOLERANCE_PCT=0` and `RECON_FUZZY_HARD_CAP_INR=0` are set
- **THEN** no rows are classified `MATCHED_FUZZY`; they fall through to `MISSING_*` or `MISMATCHED`
