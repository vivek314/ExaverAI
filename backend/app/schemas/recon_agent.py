import re
from uuid import UUID

from pydantic import BaseModel, field_validator

from app.schemas.reconciliation import ReconResult

_PERIOD_RE = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$")


class ReconAgentInput(BaseModel):
    client_id: UUID
    period: str  # YYYY-MM
    register_source: str
    gstr_source: str
    gstr_type: str = "2B"

    @field_validator("period")
    @classmethod
    def _validate_period(cls, v: str) -> str:
        if not _PERIOD_RE.match(v):
            raise ValueError(f"period must be YYYY-MM, got {v!r}")
        return v


class ReconNarration(BaseModel):
    """Plain-English narration of reconciliation results.

    Kept intentionally flat (no nested models, no $ref) for OpenAI strict mode.
    """
    summary: str
    category_notes: dict[str, str]  # keyed by MatchType value e.g. "MISMATCHED"


class ReconAgentOutput(BaseModel):
    recon_result: ReconResult
    recon_id: UUID
    narration: ReconNarration | None
    escalate: bool  # True = narration validation failed; human review needed
