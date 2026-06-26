## 1. Schema Verification

- [x] 1.1 Query `reconciliations` table columns via Supabase MCP `execute_sql` — confirm `id`, `client_id`, `period`, `gstr_type`, `result_jsonb`, `status`, `created_at`, `updated_at` all exist with correct types
- [x] 1.2 Check if UNIQUE constraint on `(client_id, period, gstr_type)` exists on `reconciliations`
- [x] 1.3 Write and apply `db/migrations/0011_reconciliations_fix.sql` if any column is missing or the unique constraint is absent; skip if schema is already correct

## 2. Dependencies

- [x] 2.1 Add `pandas>=2.0`, `openpyxl>=3.1`, `rapidfuzz>=3.0` to `backend/requirements.txt`
- [x] 2.2 Add `recon_fuzzy_tolerance_pct: float = 1.0` and `recon_fuzzy_hard_cap_inr: float = 500.0` to `backend/app/config.py` Settings

## 3. Pydantic Schemas

- [x] 3.1 Create `backend/app/schemas/reconciliation.py` with `MatchType` enum (`MATCHED`, `MATCHED_FUZZY`, `MISMATCHED`, `TIMING_DIFFERENCE`, `MISSING_IN_REGISTER`, `MISSING_IN_GSTR`, `RCM`), `ReconRow`, `ReconSummary`, `ReconResult` models; all monetary fields as `Decimal`; custom JSON serialiser for `Decimal` → `str`

## 4. Fixture Data

- [x] 4.1 Create `tests/fixtures/recon/purchase_register.xlsx` — 20-row realistic fixture covering all 7 cause categories (MATCHED ×5, MATCHED_FUZZY ×2, MISMATCHED ×2, TIMING_DIFFERENCE ×3, MISSING_IN_GSTR ×3, MISSING_IN_REGISTER ×3, RCM ×2)
- [x] 4.2 Create `tests/fixtures/recon/gstr2b.json` — corresponding GSTR-2B JSON in real GSTN portal format (b2b section) matching the fixture register
- [x] 4.3 Create `tests/fixtures/recon/expected_result.json` — serialised `ReconResult` with exact match types and cause labels for every row in the fixture

## 5. Register Loader

- [x] 5.1 Create `backend/app/tools/register_loader.py` with `load_register(file_id: str) -> pd.DataFrame`: download from Supabase Storage, detect Excel/CSV, apply alias map for common header variants, return canonical columns with Decimal monetary types
- [x] 5.2 Add alias map covering Tally, Busy, and portal download header variants for all canonical columns

## 6. GSTR Loader

- [x] 6.1 Create `backend/app/tools/gstr_loader.py` with `load_gstr(file_id: str, gstr_type: str) -> pd.DataFrame`: handle GSTR-2B JSON (parse `b2b` section) and GSTR-3B Excel (parse Table 4), return canonical columns with Decimal monetary types; set `period` from filing period header (fp field), not invoice date

## 7. Reconciliation Engine

- [x] 7.1 Create `backend/app/tools/reconciliation.py` with `_normalise_inv_no(s: str) -> str` and `reconcile(register_df, gstr_df, client_id, period, gstr_type) -> ReconResult`
- [x] 7.2 Implement exact-key match on `(gstin, normalised_inv_no, period_month)` → `MATCHED`
- [x] 7.3 Implement fuzzy amount match for unmatched register rows (same GSTIN, within tolerance from config) → `MATCHED_FUZZY`
- [x] 7.4 Implement timing-difference detection (check periods N-1 and N+1) → `TIMING_DIFFERENCE`
- [x] 7.5 Classify remaining unmatched rows → `MISSING_IN_GSTR` / `MISSING_IN_REGISTER`
- [x] 7.6 Implement RCM detection (zero-tax row in register with no GSTR entry expected) → `RCM`
- [x] 7.7 Compute `ReconSummary` totals in `Decimal`; set `arithmetic_check` flag
- [x] 7.8 Confirm no OpenAI/Gemini calls anywhere in `reconciliation.py` (fully deterministic)

## 8. Reconciliation CRUD

- [x] 8.1 Create `backend/app/tools/recon_crud.py` with `save_reconciliation(result: ReconResult) -> UUID`: serialise result, upsert to `reconciliations` on `(client_id, period, gstr_type)`, return row UUID

## 9. Acceptance Route

- [x] 9.1 Add `POST /dev/recon-test` to `backend/app/routers/dev.py`: load fixture files from `tests/fixtures/recon/` (as local path, not Supabase), call `reconcile`, assert result matches `expected_result.json` exactly, return `{"pass": true, "summary": ...}` or `{"pass": false, "diff": ...}`

## 10. Rebuild and Verify

- [x] 10.1 Rebuild backend Docker image: `docker compose -f infra/docker-compose.yml build backend`
- [x] 10.2 Start the stack: `docker compose -f infra/docker-compose.yml up -d`
- [x] 10.3 Call `POST /dev/recon-test` — verify `{"pass": true}` and summary shows correct counts for all 7 cause categories
- [x] 10.4 Verify `arithmetic_check: true` in the response
- [x] 10.5 Verify no floating-point values in the response (all monetary fields are strings)
