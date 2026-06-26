from uuid import UUID

from app.dependencies import get_supabase
from app.schemas.document import DocMeta


def save_document_record(meta: DocMeta) -> UUID:
    supabase = get_supabase()

    # Upsert on storage_path — return existing id if duplicate
    existing = (
        supabase.table("documents")
        .select("id")
        .eq("storage_path", meta.storage_path)
        .maybe_single()
        .execute()
    )
    if existing and existing.data:
        return UUID(existing.data["id"])

    result = (
        supabase.table("documents")
        .insert({
            "firm_id": str(meta.firm_id),
            "client_id": str(meta.client_id),
            "type": meta.doc_type,
            "period": meta.period,
            "storage_path": meta.storage_path,
            "ocr_confidence": meta.ocr_confidence,
            "extracted_fields_jsonb": meta.extracted_fields,
            "status": meta.status,
        })
        .execute()
    )
    return UUID(result.data[0]["id"])


def resolve_client(channel: str, address: str) -> str:
    normalized = address.lower()
    supabase = get_supabase()

    result = (
        supabase.table("contacts")
        .select("client_id")
        .eq("channel", channel)
        .eq("address", normalized)
        .maybe_single()
        .execute()
    )
    if result and result.data:
        return result.data["client_id"]
    return "UNMAPPED"
