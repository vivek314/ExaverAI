from pydantic import BaseModel


class Chunk(BaseModel):
    id: str
    source_id: str
    doc_type: str
    section_id: str | None = None
    circular_id: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    text: str
    parent_id: str | None = None
    score: float = 0.0
