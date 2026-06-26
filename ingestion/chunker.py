"""Structure-aware chunker for CGST Act sections and GST circulars."""
import re
import tiktoken

_enc = tiktoken.get_encoding("cl100k_base")

_ACT_SPLIT_RE = re.compile(
    r"(?=^(?:\(\d+\)|\([a-z]\)|Explanation\s*:|Provided\s+that))",
    re.MULTILINE,
)
_CIRCULAR_SPLIT_RE = re.compile(
    r"(?=^\d+[\.\d]*\s+)",
    re.MULTILINE,
)


def _token_count(text: str) -> int:
    return len(_enc.encode(text))


def _split_text(text: str, doc_type: str) -> list[str]:
    pattern = _CIRCULAR_SPLIT_RE if doc_type == "circular" else _ACT_SPLIT_RE
    parts = pattern.split(text)
    return [p.strip() for p in parts if p.strip()]


def chunk_document(
    text: str,
    source_id: str,
    doc_type: str,
    metadata: dict,
    max_tokens: int = 400,
) -> list[dict]:
    """
    Returns a flat list of chunk dicts. Parent chunks have parent_id=None.
    Child chunks point back to their parent via parent_id (a local index marker
    resolved to a real UUID by ingest.py after DB insert).
    """
    paragraphs = _split_text(text, doc_type)
    chunks: list[dict] = []
    parent_idx = None

    for para in paragraphs:
        if not para:
            continue
        tokens = _token_count(para)

        if tokens <= max_tokens:
            chunk = _make_chunk(para, source_id, metadata, parent_idx)
            if parent_idx is None:
                parent_idx = len(chunks)
            chunks.append(chunk)
        else:
            # paragraph too large — sentence-split it
            sentences = re.split(r"(?<=\.)\s+", para)
            current, current_tokens = [], 0
            for sentence in sentences:
                st = _token_count(sentence)
                if current_tokens + st > max_tokens and current:
                    chunk = _make_chunk(" ".join(current), source_id, metadata, parent_idx)
                    if parent_idx is None:
                        parent_idx = len(chunks)
                    chunks.append(chunk)
                    current, current_tokens = [sentence], st
                else:
                    current.append(sentence)
                    current_tokens += st
            if current:
                chunk = _make_chunk(" ".join(current), source_id, metadata, parent_idx)
                if parent_idx is None:
                    parent_idx = len(chunks)
                chunks.append(chunk)

    # first chunk of each document is the parent (no parent_id)
    if chunks:
        chunks[0]["parent_idx"] = None  # parent row

    return chunks


def _make_chunk(text: str, source_id: str, metadata: dict, parent_idx) -> dict:
    return {
        "text": text,
        "source_id": source_id,
        "doc_type": metadata.get("doc_type"),
        "section_id": metadata.get("section_id"),
        "circular_id": metadata.get("circular_id"),
        "effective_from": metadata.get("effective_from"),
        "effective_to": metadata.get("effective_to"),
        "parent_idx": parent_idx,  # resolved to UUID by ingest.py
    }
