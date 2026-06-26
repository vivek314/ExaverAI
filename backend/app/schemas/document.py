from uuid import UUID

from pydantic import BaseModel


class DocMeta(BaseModel):
    firm_id: UUID
    client_id: UUID
    doc_type: str
    period: str | None = None
    storage_path: str
    ocr_confidence: float | None = None
    extracted_fields: dict = {}
    status: str = "received"
