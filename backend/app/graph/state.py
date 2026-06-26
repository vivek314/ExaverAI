from __future__ import annotations

from typing import Optional
from typing_extensions import TypedDict
from uuid import UUID

from app.schemas.reconciliation import ReconResult
from app.schemas.recon_agent import ReconNarration


class GraphState(TypedDict, total=False):
    # Identity / task routing
    client_id: Optional[UUID]
    period: Optional[str]           # YYYY-MM
    gstr_type: Optional[str]        # "2B", "2A", "3B"

    # Reconciliation inputs
    register_source: Optional[str]  # file path or Supabase storage key
    gstr_source: Optional[str]

    # Reconciliation outputs
    recon_result: Optional[ReconResult]
    recon_id: Optional[UUID]
    recon_narration: Optional[ReconNarration]

    # Control
    escalate: bool                  # True = LLM narration failed, human review needed
    audit_thread_id: Optional[str]
