## Why

The flagship demo flow (GST mismatch notice → reconcile → draft reply) is blocked at the reconciliation step. Phase 5 delivers the deterministic `reconcile` engine that compares a client's purchase/sales register against GSTR-2B/3B exports, producing a structured mismatch report with cause labels — no LLM, arithmetic exact.

## What Changes

- New tool `load_register` — parse purchase/sales register Excel/CSV (or Tally XML export) into a normalised DataFrame
- New tool `load_gstr` — parse GSTR-2B/3B JSON/Excel exports into a normalised DataFrame
- New tool `reconcile` — deterministic pandas engine: normalise invoice numbers, fuzzy-match within tolerance, handle timing differences, amendments, credit notes, and RCM; classify each row as MATCHED / MISMATCHED / MISSING_IN_REGISTER / MISSING_IN_GSTR with a cause label
- New tool `save_reconciliation` — persist `ReconResult` to the `reconciliations` table
- New `ReconResult` Pydantic schema — full typed contract for the reconciliation output
- New fixture dataset in `tests/fixtures/recon/` — realistic GSTR-2B + purchase register pair with deliberate mismatches covering all cause categories
- New acceptance route `POST /dev/recon-test` — runs the full pipeline against the fixture and asserts correctness

## Capabilities

### New Capabilities
- `register-loader`: Parse purchase/sales register files (Excel/CSV/Tally XML) into a normalised DataFrame with canonical column names
- `gstr-loader`: Parse GSTR-2B and GSTR-3B export files (JSON/Excel) into a normalised DataFrame
- `reconciliation-engine`: Deterministic pandas reconciliation — invoice matching, mismatch classification, cause labelling, arithmetic totals
- `reconciliation-crud`: Save and retrieve reconciliation results from the `reconciliations` Supabase table

### Modified Capabilities
- `supabase-schema`: `reconciliations` table must be confirmed to exist with correct columns (it was defined in Phase 0 schema but not validated in any prior phase acceptance test)

## Impact

- New files: `backend/app/tools/reconciliation.py`, `backend/app/schemas/reconciliation.py`, `backend/app/routers/dev.py` (new route appended)
- New dependency: `pandas>=2.0`, `openpyxl>=3.1`, `rapidfuzz>=3.0` added to `backend/requirements.txt`
- New fixture files: `tests/fixtures/recon/purchase_register.xlsx`, `tests/fixtures/recon/gstr2b.json`
- No breaking changes to existing tools or routes
