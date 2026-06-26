from pydantic import BaseModel, field_validator


class OCRResult(BaseModel):
    text: str
    confidence: float
    blocks: list[dict]

    @field_validator("confidence")
    @classmethod
    def confidence_in_range(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"confidence must be in [0.0, 1.0], got {v}")
        return v
