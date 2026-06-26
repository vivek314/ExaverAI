from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, field_serializer


class MatchType(str, Enum):
    MATCHED = "MATCHED"
    MATCHED_FUZZY = "MATCHED_FUZZY"
    MISMATCHED = "MISMATCHED"
    TIMING_DIFFERENCE = "TIMING_DIFFERENCE"
    MISSING_IN_REGISTER = "MISSING_IN_REGISTER"
    MISSING_IN_GSTR = "MISSING_IN_GSTR"
    RCM = "RCM"


class ReconRow(BaseModel):
    gstin: str
    invoice_no: str
    invoice_date: str | None = None
    period: str
    match_type: MatchType
    register_amount: Decimal | None = None
    gstr_amount: Decimal | None = None
    diff: Decimal = Decimal("0")
    cause: str = ""

    @field_serializer("register_amount", "gstr_amount", "diff")
    def serialise_decimal(self, v: Decimal | None) -> str | None:
        return str(v) if v is not None else None


class ReconSummary(BaseModel):
    total_invoices_register: int = 0
    total_invoices_gstr: int = 0
    matched: int = 0
    matched_fuzzy: int = 0
    mismatched: int = 0
    timing_difference: int = 0
    missing_in_register: int = 0
    missing_in_gstr: int = 0
    rcm: int = 0


class ReconResult(BaseModel):
    client_id: UUID
    period: str
    gstr_type: str
    summary: ReconSummary
    rows: list[ReconRow]
    total_taxable_register: Decimal = Decimal("0")
    total_taxable_gstr: Decimal = Decimal("0")
    total_taxable_diff: Decimal = Decimal("0")
    arithmetic_check: bool = False

    @field_serializer("total_taxable_register", "total_taxable_gstr", "total_taxable_diff")
    def serialise_decimal(self, v: Decimal) -> str:
        return str(v)
