import re

from openai import OpenAI

from app.config import settings
from app.schemas.invoice import InvoiceFields

# Valid Indian state/UT codes as of GST rollout
_VALID_STATE_CODES = {
    "01", "02", "03", "04", "05", "06", "07", "08", "09", "10",
    "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "25", "26", "27", "28", "29", "30",
    "31", "32", "33", "34", "35", "36", "37", "38",
}

# Characters used in GSTIN check-digit calculation (base-36 with specific ordering)
_GSTIN_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def validate_gstin(gstin: str) -> bool:
    gstin = gstin.upper()

    if len(gstin) != 15:
        return False

    state_code = gstin[:2]
    if state_code not in _VALID_STATE_CODES:
        return False

    pan = gstin[2:12]
    if not _PAN_RE.match(pan):
        return False

    # Character 13: entity code (1-9 or A-Z)
    entity = gstin[12]
    if not (entity.isdigit() and entity != "0") and not entity.isalpha():
        return False

    # Character 14: must be Z
    if gstin[13] != "Z":
        return False

    # Check digit (character 15): GSTIN Luhn-variant
    expected_check = _gstin_check_digit(gstin[:14])
    return gstin[14] == expected_check


def _gstin_check_digit(s: str) -> str:
    total = 0
    for i, ch in enumerate(s):
        val = _GSTIN_CHARS.index(ch)
        if i % 2 != 0:
            val *= 2
        total += val // len(_GSTIN_CHARS) + val % len(_GSTIN_CHARS)
    remainder = total % len(_GSTIN_CHARS)
    check = (len(_GSTIN_CHARS) - remainder) % len(_GSTIN_CHARS)
    return _GSTIN_CHARS[check]


def extract_invoice_fields(source: str, is_file_id: bool = False) -> InvoiceFields:
    if is_file_id:
        from app.tools.ocr import ocr_extract
        ocr_result = ocr_extract(source)
        text = ocr_result.text
    else:
        text = source

    client = OpenAI(api_key=settings.openai_api_key)
    completion = client.beta.chat.completions.parse(
        model=settings.openai_extraction_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an invoice parser. Extract structured fields from Indian GST invoice text. "
                    "For each field, also provide a confidence score (0.0-1.0) reflecting how certain you are. "
                    "Amounts must be floats (no commas or currency symbols). "
                    "invoice_date must be ISO-8601 (YYYY-MM-DD) if determinable, else null. "
                    "Leave fields null if not present in the text."
                ),
            },
            {"role": "user", "content": text},
        ],
        response_format=InvoiceFields,
    )

    result = completion.choices[0].message.parsed
    result.raw_text = text
    result.extraction_model = settings.openai_extraction_model

    if result.supplier_gstin is not None:
        if not validate_gstin(result.supplier_gstin):
            result.supplier_gstin_confidence = 0.0

    return result
