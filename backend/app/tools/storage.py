from app.dependencies import get_supabase

BUCKET = "documents"
REQUIRED_KEYS = {"firm_id", "client_id", "filename"}


def store_file(file_bytes: bytes, metadata: dict) -> str:
    missing = REQUIRED_KEYS - metadata.keys()
    if missing:
        raise ValueError(f"store_file: missing required metadata keys: {missing}")

    path = f"{metadata['firm_id']}/{metadata['client_id']}/{metadata['filename']}"
    supabase = get_supabase()
    supabase.storage.from_(BUCKET).upload(
        path=path,
        file=file_bytes,
        file_options={"upsert": "true"},
    )
    return path
