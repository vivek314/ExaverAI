import io
import os
from decimal import Decimal, InvalidOperation

import pandas as pd

from app.dependencies import get_supabase

# Canonical column names → accepted aliases (case-insensitive, strip whitespace)
_ALIAS_MAP: dict[str, list[str]] = {
    "gstin": [
        "gstin of supplier",
        "gstin/uin of supplier",
        "supplier gstin",
        "party gstin",
        "gstin_supplier",
        "gstin",
    ],
    "invoice_no": [
        "invoice no",
        "invoice number",
        "bill no",
        "bill number",
        "voucher no",
        "voucher number",
        "ref no",
        "invoice_no",
        "inv no",
        "inv number",
    ],
    "invoice_date": [
        "invoice date",
        "bill date",
        "voucher date",
        "date",
        "invoice_date",
        "inv date",
    ],
    "taxable_amount": [
        "taxable amount",
        "taxable value",
        "taxable amt",
        "assessable amount",
        "assessable value",
        "basic amount",
        "taxable_amount",
        "taxable_value",
    ],
    "igst": ["igst", "igst amount", "integrated gst", "igst_amount"],
    "cgst": ["cgst", "cgst amount", "central gst", "cgst_amount"],
    "sgst": ["sgst", "sgst amount", "state gst", "utgst", "sgst/utgst", "sgst_amount"],
    "invoice_value": [
        "invoice value",
        "total amount",
        "total value",
        "bill amount",
        "invoice_value",
        "total_amount",
    ],
}


def _build_rename_map(columns: list[str]) -> dict[str, str]:
    """Map raw column names → canonical names using alias table."""
    normalised = {c: c.strip().lower() for c in columns}
    rename = {}
    for canon, aliases in _ALIAS_MAP.items():
        alias_set = {a.lower() for a in aliases}
        for raw, norm in normalised.items():
            if norm in alias_set:
                rename[raw] = canon
                break
    return rename


def _to_decimal(val) -> Decimal:
    try:
        return Decimal(str(int(val))) if float(val) == int(float(val)) else Decimal(str(round(float(val), 2)))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _parse_df(data: bytes, filename: str) -> pd.DataFrame:
    ext = os.path.splitext(filename)[1].lower()
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(io.BytesIO(data))
    else:
        df = pd.read_csv(io.BytesIO(data))

    rename_map = _build_rename_map(list(df.columns))
    df = df.rename(columns=rename_map)

    required = ["gstin", "invoice_no", "invoice_date", "taxable_amount"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Register missing required columns after alias resolution: {missing}")

    for col in ["taxable_amount", "igst", "cgst", "sgst", "invoice_value"]:
        if col in df.columns:
            df[col] = df[col].apply(_to_decimal)

    df["invoice_no"] = df["invoice_no"].astype(str).str.strip()
    df["gstin"] = df["gstin"].astype(str).str.strip()
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], dayfirst=False).dt.strftime("%Y-%m-%d")
    df["period"] = df["invoice_date"].str[:7]  # YYYY-MM

    return df


def load_register(source: str) -> pd.DataFrame:
    """Load purchase register. source: local file path OR Supabase Storage file_id."""
    if os.path.exists(source):
        with open(source, "rb") as f:
            data = f.read()
        filename = os.path.basename(source)
    else:
        client = get_supabase()
        resp = client.storage.from_("registers").download(source)
        data = resp
        filename = source.rsplit("/", 1)[-1]

    return _parse_df(data, filename)
