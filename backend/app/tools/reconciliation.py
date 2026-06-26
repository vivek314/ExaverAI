import re
from decimal import Decimal
from uuid import UUID

import pandas as pd

from app.config import settings
from app.schemas.reconciliation import (
    MatchType,
    ReconResult,
    ReconRow,
    ReconSummary,
)

_NON_ALNUM = re.compile(r"[^A-Z0-9]")


def _normalise_inv_no(s: str) -> str:
    return _NON_ALNUM.sub("", str(s).upper())


def _period_from_date(date_str: str) -> str:
    return str(date_str)[:7]  # YYYY-MM


def _is_rcm(gstin: str) -> bool:
    return str(gstin).startswith("00")


def _within_fuzzy_tolerance(reg_amt: Decimal, gstr_amt: Decimal) -> bool:
    diff = abs(reg_amt - gstr_amt)
    tol_pct = reg_amt * Decimal(str(settings.recon_fuzzy_tolerance_pct)) / Decimal("100")
    hard_cap = Decimal(str(settings.recon_fuzzy_hard_cap_inr))
    return diff < hard_cap and diff <= tol_pct


def reconcile(
    register_df: pd.DataFrame,
    gstr_df: pd.DataFrame,
    client_id: UUID,
    period: str,
    gstr_type: str = "2B",
) -> ReconResult:
    """Fully deterministic reconciliation. No LLM calls."""
    rows: list[ReconRow] = []

    # Build lookup indices (gstin, normalised_inv_no) → row dicts
    def _build_index(df: pd.DataFrame) -> dict[tuple[str, str], dict]:
        idx = {}
        for _, r in df.iterrows():
            key = (str(r["gstin"]), _normalise_inv_no(r["invoice_no"]))
            if key not in idx:
                idx[key] = r.to_dict()
        return idx

    # Split register into period-N rows (primary) and others (for timing diff lookup)
    reg_n = register_df[register_df["period"] == period].copy()
    reg_other = register_df[register_df["period"] != period].copy()

    # Split GSTR into period-N rows (primary) and others (for timing diff lookup)
    gstr_n = gstr_df[gstr_df["period"] == period].copy()
    gstr_other = gstr_df[gstr_df["period"] != period].copy()

    gstr_n_idx = _build_index(gstr_n)
    gstr_all_idx = _build_index(pd.concat([gstr_n, gstr_other], ignore_index=True))
    reg_all_idx = _build_index(pd.concat([reg_n, reg_other], ignore_index=True))

    matched_gstr_keys: set[tuple[str, str]] = set()
    matched_reg_keys: set[tuple[str, str]] = set()

    # ── Step 1: RCM detection (zero-tax rows with 00* GSTIN) ─────────────────
    for _, r in reg_n.iterrows():
        if not _is_rcm(r["gstin"]):
            continue
        rows.append(ReconRow(
            gstin=r["gstin"],
            invoice_no=r["invoice_no"],
            invoice_date=r.get("invoice_date"),
            period=period,
            match_type=MatchType.RCM,
            register_amount=r["taxable_amount"],
            gstr_amount=None,
            diff=r["taxable_amount"],
            cause="rcm",
        ))
        matched_reg_keys.add((r["gstin"], _normalise_inv_no(r["invoice_no"])))

    # ── Step 2: Exact match within period N ───────────────────────────────────
    unmatched_reg = []
    for _, r in reg_n.iterrows():
        reg_key = (r["gstin"], _normalise_inv_no(r["invoice_no"]))
        if reg_key in matched_reg_keys:
            continue
        g = gstr_n_idx.get(reg_key)
        if g is None:
            unmatched_reg.append(r)
            continue

        reg_amt = Decimal(str(r["taxable_amount"]))
        gstr_amt = Decimal(str(g["taxable_amount"]))
        diff = reg_amt - gstr_amt

        if diff == Decimal("0"):
            mt = MatchType.MATCHED
            cause = ""
        elif _within_fuzzy_tolerance(reg_amt, gstr_amt):
            mt = MatchType.MATCHED_FUZZY
            cause = "fuzzy_match"
        else:
            mt = MatchType.MISMATCHED
            cause = "amount_mismatch"

        rows.append(ReconRow(
            gstin=r["gstin"],
            invoice_no=r["invoice_no"],
            invoice_date=r.get("invoice_date"),
            period=period,
            match_type=mt,
            register_amount=reg_amt,
            gstr_amount=gstr_amt,
            diff=diff,
            cause=cause,
        ))
        matched_reg_keys.add(reg_key)
        matched_gstr_keys.add(reg_key)

    # ── Step 3: Classify unmatched register period-N rows ────────────────────
    for r in unmatched_reg:
        reg_key = (r["gstin"], _normalise_inv_no(r["invoice_no"]))
        reg_amt = Decimal(str(r["taxable_amount"]))

        # Check GSTR across all periods for timing difference
        g = gstr_all_idx.get(reg_key)
        if g is not None and reg_key not in matched_gstr_keys:
            gstr_amt = Decimal(str(g["taxable_amount"]))
            rows.append(ReconRow(
                gstin=r["gstin"],
                invoice_no=r["invoice_no"],
                invoice_date=r.get("invoice_date"),
                period=period,
                match_type=MatchType.TIMING_DIFFERENCE,
                register_amount=reg_amt,
                gstr_amount=gstr_amt,
                diff=reg_amt - gstr_amt,
                cause="timing_difference",
            ))
            matched_reg_keys.add(reg_key)
            matched_gstr_keys.add(reg_key)
        else:
            rows.append(ReconRow(
                gstin=r["gstin"],
                invoice_no=r["invoice_no"],
                invoice_date=r.get("invoice_date"),
                period=period,
                match_type=MatchType.MISSING_IN_GSTR,
                register_amount=reg_amt,
                gstr_amount=None,
                diff=reg_amt,
                cause="missing_in_gstr",
            ))
            matched_reg_keys.add(reg_key)

    # ── Step 4: Register rows from other periods that appear in GSTR period-N ─
    for _, r in reg_other.iterrows():
        reg_key = (r["gstin"], _normalise_inv_no(r["invoice_no"]))
        if reg_key in matched_reg_keys:
            continue
        g = gstr_n_idx.get(reg_key)
        if g is not None:
            reg_amt = Decimal(str(r["taxable_amount"]))
            gstr_amt = Decimal(str(g["taxable_amount"]))
            rows.append(ReconRow(
                gstin=r["gstin"],
                invoice_no=r["invoice_no"],
                invoice_date=r.get("invoice_date"),
                period=period,
                match_type=MatchType.TIMING_DIFFERENCE,
                register_amount=reg_amt,
                gstr_amount=gstr_amt,
                diff=reg_amt - gstr_amt,
                cause="timing_difference",
            ))
            matched_reg_keys.add(reg_key)
            matched_gstr_keys.add(reg_key)

    # ── Step 5: GSTR period-N rows with no register match ────────────────────
    for _, g in gstr_n.iterrows():
        gstr_key = (g["gstin"], _normalise_inv_no(g["invoice_no"]))
        if gstr_key in matched_gstr_keys:
            continue
        gstr_amt = Decimal(str(g["taxable_amount"]))

        # Check register across all periods for timing difference
        r = reg_all_idx.get(gstr_key)
        if r is not None:
            reg_amt = Decimal(str(r["taxable_amount"]))
            rows.append(ReconRow(
                gstin=g["gstin"],
                invoice_no=g["invoice_no"],
                invoice_date=g.get("invoice_date"),
                period=period,
                match_type=MatchType.TIMING_DIFFERENCE,
                register_amount=reg_amt,
                gstr_amount=gstr_amt,
                diff=reg_amt - gstr_amt,
                cause="timing_difference",
            ))
            matched_gstr_keys.add(gstr_key)
        else:
            rows.append(ReconRow(
                gstin=g["gstin"],
                invoice_no=g["invoice_no"],
                invoice_date=g.get("invoice_date"),
                period=period,
                match_type=MatchType.MISSING_IN_REGISTER,
                register_amount=None,
                gstr_amount=gstr_amt,
                diff=-gstr_amt,
                cause="missing_in_register",
            ))
            matched_gstr_keys.add(gstr_key)

    # ── Step 6: Totals and summary ────────────────────────────────────────────
    total_reg = sum(
        (r.register_amount for r in rows if r.register_amount is not None),
        Decimal("0"),
    )
    total_gstr = sum(
        (r.gstr_amount for r in rows if r.gstr_amount is not None),
        Decimal("0"),
    )
    total_diff = total_reg - total_gstr

    sum_row_diffs = sum((r.diff for r in rows), Decimal("0"))
    arithmetic_check = sum_row_diffs == total_diff

    summary = ReconSummary(
        total_invoices_register=len(register_df),
        total_invoices_gstr=len(gstr_n),
        matched=sum(1 for r in rows if r.match_type == MatchType.MATCHED),
        matched_fuzzy=sum(1 for r in rows if r.match_type == MatchType.MATCHED_FUZZY),
        mismatched=sum(1 for r in rows if r.match_type == MatchType.MISMATCHED),
        timing_difference=sum(1 for r in rows if r.match_type == MatchType.TIMING_DIFFERENCE),
        missing_in_register=sum(1 for r in rows if r.match_type == MatchType.MISSING_IN_REGISTER),
        missing_in_gstr=sum(1 for r in rows if r.match_type == MatchType.MISSING_IN_GSTR),
        rcm=sum(1 for r in rows if r.match_type == MatchType.RCM),
    )

    return ReconResult(
        client_id=client_id,
        period=period,
        gstr_type=gstr_type,
        summary=summary,
        rows=rows,
        total_taxable_register=total_reg,
        total_taxable_gstr=total_gstr,
        total_taxable_diff=total_diff,
        arithmetic_check=arithmetic_check,
    )
