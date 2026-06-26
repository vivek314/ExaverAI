from __future__ import annotations

import logging

from openai import OpenAI
from pydantic import ValidationError

from app.config import settings
from app.graph.state import GraphState
from app.schemas.recon_agent import ReconNarration
from app.tools.gstr_loader import load_gstr
from app.tools.recon_crud import save_reconciliation
from app.tools.reconciliation import reconcile
from app.tools.register_loader import load_register

logger = logging.getLogger(__name__)

_NARRATION_SYSTEM = (
    "You are a GST audit assistant. Given a reconciliation result, produce a brief "
    "plain-English narration. Return JSON matching the required schema exactly."
)


def _narration_attempt(client: OpenAI, recon_json: str, repair_hint: str | None = None) -> tuple[ReconNarration | None, str | None]:
    """Single narration attempt. Returns (narration, error_message)."""
    messages = [
        {"role": "system", "content": _NARRATION_SYSTEM},
        {"role": "user", "content": f"Reconciliation result:\n{recon_json}"},
    ]
    if repair_hint:
        messages.append({
            "role": "user",
            "content": f"Your previous response failed validation: {repair_hint}\nPlease correct and return valid JSON.",
        })
    try:
        completion = client.beta.chat.completions.parse(
            model=settings.openai_extraction_model,
            messages=messages,
            response_format=ReconNarration,
        )
        narration = completion.choices[0].message.parsed
        if narration is None:
            return None, "Response parsed to None"
        return narration, None
    except ValidationError as exc:
        return None, str(exc)
    except Exception as exc:
        logger.warning("Narration call failed: %s", exc)
        return None, str(exc)


def run_recon_agent(state: GraphState) -> dict:
    """Reconciliation agent node. Deterministic tools + LLM narration with repair loop.

    Returns a dict of GraphState keys to update.
    """
    client_id = state["client_id"]
    period = state["period"]
    register_source = state["register_source"]
    gstr_source = state["gstr_source"]
    gstr_type = state.get("gstr_type") or "2B"

    # ── Deterministic pipeline ────────────────────────────────────────────────
    register_df = load_register(register_source)
    gstr_df = load_gstr(gstr_source, gstr_type=gstr_type)
    recon_result = reconcile(register_df, gstr_df, client_id, period, gstr_type)
    recon_id = save_reconciliation(recon_result)

    # ── LLM narration with validation/repair ─────────────────────────────────
    oai = OpenAI(api_key=settings.openai_api_key)
    recon_json = recon_result.model_dump_json()

    narration, error = _narration_attempt(oai, recon_json)
    if narration is None:
        # One repair attempt with specific error feedback
        narration, _ = _narration_attempt(oai, recon_json, repair_hint=error)

    return {
        "recon_result": recon_result,
        "recon_id": recon_id,
        "recon_narration": narration,
        "escalate": narration is None,
    }
