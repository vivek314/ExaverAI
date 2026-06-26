import io
import json
import os
from decimal import Decimal, InvalidOperation

import pandas as pd

from app.dependencies import get_supabase


def _to_decimal(val) -> Decimal:
    try:
        f = float(val)
        return Decimal(str(int(f))) if f == int(f) else Decimal(str(round(f, 2)))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _fp_to_period(fp: str) -> str:
    """Convert GSTN filing period string 'MMYYYY' → 'YYYY-MM'."""
    fp = str(fp).zfill(6)
    mm, yyyy = fp[:2], fp[2:]
    return f"{yyyy}-{mm}"


def _parse_gstr2b_json(data: bytes) -> pd.DataFrame:
    """Parse GSTR-2B JSON. Supports two formats:
    1. Real GSTN single-period: {"data": {"fp": "MMYYYY", "b2b": [...]}}
    2. Multi-period fixture:     {"filings": [{"fp": "MMYYYY", "b2b": [...]}, ...]}
    """
    obj = json.loads(data)
    rows = []

    # Normalise to a list of filing sections
    if "filings" in obj:
        sections = obj["filings"]
    elif "data" in obj:
        d = obj["data"]
        sections = [d] if isinstance(d, dict) else d
    else:
        sections = [obj]

    for section in sections:
        period = _fp_to_period(section.get("fp", "112023"))
        for supplier in section.get("b2b", []):
            ctin = str(supplier.get("ctin", "")).strip()
            for inv in supplier.get("inv", []):
                inum = str(inv.get("inum", "")).strip()
                # Parse date DD-MM-YYYY → YYYY-MM-DD
                raw_date = str(inv.get("idt", ""))
                try:
                    inv_date = pd.to_datetime(raw_date, dayfirst=True).strftime("%Y-%m-%d")
                except Exception:
                    inv_date = None

                txval = Decimal("0")
                igst = Decimal("0")
                cgst = Decimal("0")
                sgst = Decimal("0")
                for item in inv.get("itms", []):
                    det = item.get("itm_det", {})
                    txval += _to_decimal(det.get("txval", 0))
                    igst += _to_decimal(det.get("igst", 0))
                    cgst += _to_decimal(det.get("cgst", 0))
                    sgst += _to_decimal(det.get("sgst", 0))

                rows.append({
                    "gstin": ctin,
                    "invoice_no": inum,
                    "invoice_date": inv_date,
                    "period": period,
                    "taxable_amount": txval,
                    "igst": igst,
                    "cgst": cgst,
                    "sgst": sgst,
                })

    if not rows:
        return pd.DataFrame(columns=["gstin", "invoice_no", "invoice_date", "period",
                                     "taxable_amount", "igst", "cgst", "sgst"])
    return pd.DataFrame(rows)


def _parse_gstr3b_excel(data: bytes) -> pd.DataFrame:
    """Parse GSTR-3B Excel Table 4 (ITC available). Returns summary-level DataFrame."""
    df = pd.read_excel(io.BytesIO(data))
    # GSTR-3B is summary only — return as-is for manual review
    return df


def _fetch_bytes(source: str) -> tuple[bytes, str]:
    if os.path.exists(source):
        with open(source, "rb") as f:
            return f.read(), os.path.basename(source)
    client = get_supabase()
    data = client.storage.from_("gstr").download(source)
    return data, source.rsplit("/", 1)[-1]


def load_gstr(source: str, gstr_type: str = "2B") -> pd.DataFrame:
    """Load GSTR data. source: local file path OR Supabase Storage file_id.
    gstr_type: '2B' (JSON) or '3B' (Excel).
    Returns canonical DataFrame with period set from filing period (fp), not invoice date.
    """
    data, filename = _fetch_bytes(source)
    ext = os.path.splitext(filename)[1].lower()

    if gstr_type == "2B" or ext == ".json":
        return _parse_gstr2b_json(data)
    elif gstr_type == "3B" or ext in (".xlsx", ".xls"):
        return _parse_gstr3b_excel(data)
    else:
        raise ValueError(f"Cannot infer GSTR type from filename '{filename}'; pass gstr_type explicitly")
