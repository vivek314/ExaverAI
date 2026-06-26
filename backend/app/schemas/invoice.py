from pydantic import BaseModel, field_validator


class InvoiceFields(BaseModel):
    supplier_name: str | None = None
    supplier_name_confidence: float | None = None

    supplier_gstin: str | None = None
    supplier_gstin_confidence: float | None = None

    invoice_number: str | None = None
    invoice_number_confidence: float | None = None

    invoice_date: str | None = None
    invoice_date_confidence: float | None = None

    taxable_amount: float | None = None
    taxable_amount_confidence: float | None = None

    cgst: float | None = None
    cgst_confidence: float | None = None

    sgst: float | None = None
    sgst_confidence: float | None = None

    igst: float | None = None
    igst_confidence: float | None = None

    total_amount: float | None = None
    total_amount_confidence: float | None = None

    raw_text: str = ""
    extraction_model: str = ""

    @field_validator(
        "supplier_name_confidence",
        "supplier_gstin_confidence",
        "invoice_number_confidence",
        "invoice_date_confidence",
        "taxable_amount_confidence",
        "cgst_confidence",
        "sgst_confidence",
        "igst_confidence",
        "total_amount_confidence",
        mode="before",
    )
    @classmethod
    def confidence_in_range(cls, v: float | None) -> float | None:
        if v is not None and not 0.0 <= v <= 1.0:
            raise ValueError(f"confidence must be in [0.0, 1.0], got {v}")
        return v
