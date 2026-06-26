## Context

Phases 1–4 delivered: document storage, OCR, field extraction, Auth/RLS, and the RAG stack. The flagship flow now needs the reconciliation step — comparing the client's purchase register against GSTR-2B (auto-populated ITC data) and/or GSTR-3B (filed summary) to find mismatches before drafting a notice reply.

The reconciliation must be **fully deterministic** — the LLM narrates causes, it never produces or alters a number. This is a hard project constraint (PROJECT.md §6).

## Goals / Non-Goals

**Goals:**
- Parse realistic Excel/CSV purchase registers and GSTR-2B JSON / GSTR-3B Excel exports into normalised DataFrames
- Match invoices between the two datasets: exact GSTIN + invoice number, falling back to fuzzy-match within ±1% amount tolerance for OCR/rounding cases
- Classify every row as: `MATCHED`, `MISMATCHED` (amount diff), `TIMING_DIFFERENCE` (present in one period but not the other), `AMENDMENT` (credit/debit note pair), `MISSING_IN_REGISTER`, `MISSING_IN_GSTR`, `RCM` (reverse-charge — no GSTR-2B entry expected)
- Arithmetic totals must be exact — no floating-point drift (use `Decimal` for all monetary columns)
- `ReconResult` Pydantic schema as the typed output contract
- Persist results to `reconciliations` table
- Acceptance test using a crafted fixture covering all cause categories

**Non-Goals:**
- GSTR-1 vs GSTR-3B comparison (sales side) — Phase 5 is purchase-side ITC only
- GSP/ASP API integration — fixture upload only in this phase
- LLM narration of causes — that is the Phase 6 agent's job
- GSTR-9/9C annual return reconciliation

## Decisions

### D1: Pandas for reconciliation, Decimal for money

pandas DataFrames are the natural tool for set-difference operations on tabular data. All monetary columns are read as `str` → `Decimal` → stored as `Decimal` throughout the pipeline. Floats are never used for money (avoids ₹0.01 drift causing false mismatches on large datasets).

### D2: Invoice number normalisation before matching

Invoice numbers in practice are inconsistent: `INV/2023-24/001` vs `INV202324001` vs `001`. Normalisation: strip all non-alphanumeric, uppercase, strip leading zeros from numeric suffixes. Normalised key = `(gstin, normalised_inv_no, period_month)`. This is tried first; fuzzy amount fallback used only when normalised key yields no match.

### D3: Fuzzy match tolerance = ±1% of invoice value, hard cap ₹500

Covers OCR rounding errors and minor Excel-vs-portal rounding differences. A match at fuzzy level is tagged `MATCHED_FUZZY` in the `match_type` column so auditors can review. Tolerance is configurable via env var `RECON_FUZZY_TOLERANCE_PCT` (default 1.0) and `RECON_FUZZY_HARD_CAP_INR` (default 500).

### D4: Timing difference detection

A row present in GSTR-2B for period N but not in the register for period N is checked in the register for periods N-1 and N+1. If found in an adjacent period, it is classified `TIMING_DIFFERENCE` (not `MISSING_IN_REGISTER`). This is the most common real-world cause of mismatches (Circular 183/2022 covers exactly this scenario).

### D5: Fixture structure

The fixture lives in `tests/fixtures/recon/`:
- `purchase_register.xlsx` — 20 rows covering: matched, amount mismatch, timing diff (N-1 and N+1), missing in register, missing in GSTR, RCM, amendment (credit note pair)
- `gstr2b.json` — corresponding GSTR-2B JSON in the real GSTN portal export format (B2B section)
- `expected_result.json` — serialised `ReconResult` used as the ground-truth assertion

### D6: `reconciliations` table schema confirmation

The `reconciliations` table was defined in Phase 0 migrations but never tested. Phase 5 will add a targeted SQL verification in the acceptance test and, if the column shape is wrong, add a corrective migration `0011_reconciliations_fix.sql`.

## Risks / Trade-offs

- **GSTN export format changes** → The GSTR-2B JSON schema is documented but GSTN has changed it in the past. Mitigation: isolate parsing behind `load_gstr()` so only one function needs updating when the format changes.
- **Tally XML variability** → Different Tally versions export slightly different XML. Mitigation: Phase 5 targets Excel/CSV only; Tally XML is explicitly a Non-Goal for this phase.
- **Decimal serialisation in Pydantic / JSON** → `Decimal` does not JSON-serialise by default. Mitigation: `ReconResult` uses a custom Pydantic validator that serialises `Decimal` as `str` for storage and API responses.
- **Large datasets (10k+ invoices)** → pandas handles this comfortably in memory for a CA firm's monthly volume. No chunking needed at this scale.

## Open Questions

- Does the `reconciliations` table have a `result_jsonb` column wide enough for a 500-row result? (Will verify in acceptance step and add migration if not.)
- Should `MATCHED_FUZZY` rows surface as warnings in the review queue? (Deferred to Phase 6 agent design — Phase 5 just labels them.)
