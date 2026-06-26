import json
from uuid import UUID

from app.schemas.reconciliation import ReconResult
from app.dependencies import get_supabase


def save_reconciliation(result: ReconResult) -> UUID:
    """Upsert reconciliation result to Supabase; return the row UUID."""
    client = get_supabase()

    payload = {
        "client_id": str(result.client_id),
        "period": result.period,
        "gstr_type": result.gstr_type,
        "result_jsonb": json.loads(result.model_dump_json()),
        "status": "complete",
    }

    resp = (
        client.table("reconciliations")
        .upsert(payload, on_conflict="client_id,period,gstr_type")
        .execute()
    )

    row = resp.data[0]
    return UUID(row["id"])
