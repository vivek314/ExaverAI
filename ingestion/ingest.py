"""
Ingestion pipeline: seed corpus → chunk → embed → upsert into corpus_chunks.
Run from project root: python ingestion/ingest.py
"""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

load_dotenv(Path(__file__).parent.parent / ".env")

from chunker import chunk_document
from embedder import embed_texts

SEED_DIR = Path(__file__).parent / "seed_corpus"
TABLE = "corpus_chunks"


def main():
    supabase_url = os.environ["SUPABASE_URL"]
    supabase_key = os.environ["SUPABASE_SERVICE_KEY"]
    client = create_client(supabase_url, supabase_key)

    manifest: list[dict] = json.loads((SEED_DIR / "manifest.json").read_text())

    for entry in manifest:
        source_id = entry["source_id"]
        filename = entry["filename"]
        text = (SEED_DIR / filename).read_text(encoding="utf-8")

        chunks = chunk_document(text, source_id, entry["doc_type"], entry)
        print(f"{source_id}: {len(chunks)} chunks")

        # insert parent chunks first to get their UUIDs
        parent_rows = [c for c in chunks if c["parent_idx"] is None]
        child_rows = [c for c in chunks if c["parent_idx"] is not None]

        parent_ids: list[str] = []
        # delete existing rows for this source (idempotent re-run)
        client.table(TABLE).delete().eq("source_id", source_id).execute()

        if parent_rows:
            texts = [r["text"] for r in parent_rows]
            embeddings = embed_texts(texts)
            rows = [
                {
                    "text": r["text"],
                    "source_id": r["source_id"],
                    "doc_type": r["doc_type"],
                    "section_id": r["section_id"],
                    "circular_id": r["circular_id"],
                    "effective_from": r["effective_from"],
                    "effective_to": r["effective_to"],
                    "parent_id": None,
                    "embedding": emb,
                }
                for r, emb in zip(parent_rows, embeddings)
            ]
            result = client.table(TABLE).insert(rows).execute()
            parent_ids = [row["id"] for row in result.data]

        if child_rows and parent_ids:
            first_parent_uuid = parent_ids[0]
            texts = [r["text"] for r in child_rows]
            embeddings = embed_texts(texts)
            rows = [
                {
                    "text": r["text"],
                    "source_id": r["source_id"],
                    "doc_type": r["doc_type"],
                    "section_id": r["section_id"],
                    "circular_id": r["circular_id"],
                    "effective_from": r["effective_from"],
                    "effective_to": r["effective_to"],
                    "parent_id": first_parent_uuid,
                    "embedding": emb,
                }
                for r, emb in zip(child_rows, embeddings)
            ]
            client.table(TABLE).insert(rows).execute()

        print(f"  -> {len(parent_rows)} parents, {len(child_rows)} children inserted")

    print("Ingestion complete.")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main()
