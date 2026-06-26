"""
Hybrid retrieval: vector search + keyword search → RRF merge → cross-encoder rerank.
effective_date_filter must be applied before results reach any agent.
"""
import calendar
import re
from datetime import date, datetime
from functools import lru_cache

from openai import OpenAI

from app.config import settings
from app.dependencies import get_supabase
from app.schemas.retrieval import Chunk

_EMBEDDING_MODEL = "text-embedding-3-large"
_EMBEDDING_DIMS = 1536
_CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_RRF_K = 60


# ---------------------------------------------------------------------------
# Effective-date filter
# ---------------------------------------------------------------------------

def effective_date_filter(chunks: list[Chunk], period: str) -> list[Chunk]:
    period_date = _parse_period(period)
    return [c for c in chunks if _in_force(c, period_date)]


def _parse_period(period: str) -> date:
    if re.fullmatch(r"\d{4}-\d{2}", period):
        year, month = int(period[:4]), int(period[5:7])
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, last_day)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
        return datetime.strptime(period, "%Y-%m-%d").date()
    raise ValueError(f"period must be YYYY-MM or YYYY-MM-DD, got: {period!r}")


def _in_force(chunk: Chunk, period_date: date) -> bool:
    if chunk.effective_from is not None:
        ef = datetime.strptime(chunk.effective_from, "%Y-%m-%d").date()
        if ef > period_date:
            return False
    if chunk.effective_to is not None:
        et = datetime.strptime(chunk.effective_to, "%Y-%m-%d").date()
        if et < period_date:
            return False
    return True


# ---------------------------------------------------------------------------
# Keyword search (tsvector FTS)
# ---------------------------------------------------------------------------

def keyword_search(query: str, top_k: int = 10) -> list[Chunk]:
    supabase = get_supabase()
    result = supabase.rpc(
        "keyword_search_corpus",
        {"query_text": query, "match_count": top_k},
    ).execute()
    return [_row_to_chunk(row) for row in (result.data or [])]


# ---------------------------------------------------------------------------
# Vector search with parent expansion
# ---------------------------------------------------------------------------

def vector_search(query: str, top_k: int = 10, filters: dict | None = None) -> list[Chunk]:
    embedding = _embed_query(query)
    supabase = get_supabase()
    params: dict = {"query_embedding": embedding, "match_count": top_k}
    if filters:
        params.update(filters)
    result = supabase.rpc("vector_search_corpus", params).execute()
    rows = result.data or []
    chunks = [_row_to_chunk(row) for row in rows]
    return _expand_parents(chunks)


def _expand_parents(chunks: list[Chunk]) -> list[Chunk]:
    """For child chunks, fetch their parent and prepend parent text."""
    supabase = get_supabase()
    parent_ids = {c.parent_id for c in chunks if c.parent_id is not None}
    if not parent_ids:
        return chunks
    parents_result = (
        supabase.table("corpus_chunks")
        .select("id,text,source_id,doc_type,section_id,circular_id,effective_from,effective_to,parent_id")
        .in_("id", list(parent_ids))
        .execute()
    )
    parent_map = {row["id"]: _row_to_chunk(row) for row in (parents_result.data or [])}
    seen_ids = {c.id for c in chunks}
    expanded: list[Chunk] = []
    for chunk in chunks:
        if chunk.parent_id and chunk.parent_id in parent_map:
            parent = parent_map[chunk.parent_id]
            if parent.id not in seen_ids:
                expanded.append(parent)
                seen_ids.add(parent.id)
        expanded.append(chunk)
    return expanded


# ---------------------------------------------------------------------------
# Cross-encoder rerank (singleton)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_cross_encoder():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(_CROSS_ENCODER_MODEL)


def rerank(query: str, chunks: list[Chunk], top_k: int = 5) -> list[Chunk]:
    if not chunks:
        return []
    # RRF merge by id if duplicates exist across keyword + vector results
    deduped = _rrf_merge(chunks)
    cross_encoder = _get_cross_encoder()
    pairs = [[query, c.text] for c in deduped]
    scores = cross_encoder.predict(pairs)
    for chunk, score in zip(deduped, scores):
        chunk.score = float(score)
    deduped.sort(key=lambda c: c.score, reverse=True)
    return deduped[:top_k]


def _rrf_merge(chunks: list[Chunk]) -> list[Chunk]:
    seen: dict[str, Chunk] = {}
    rrf_scores: dict[str, float] = {}
    for rank, chunk in enumerate(chunks):
        if chunk.id not in seen:
            seen[chunk.id] = chunk
            rrf_scores[chunk.id] = 0.0
        rrf_scores[chunk.id] += 1.0 / (_RRF_K + rank + 1)
    for cid, score in rrf_scores.items():
        seen[cid].score = score
    return sorted(seen.values(), key=lambda c: c.score, reverse=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _embed_query(text: str) -> list[float]:
    client = OpenAI(api_key=settings.openai_api_key)
    response = client.embeddings.create(
        model=_EMBEDDING_MODEL, input=[text], dimensions=_EMBEDDING_DIMS
    )
    return response.data[0].embedding


def _row_to_chunk(row: dict) -> Chunk:
    return Chunk(
        id=str(row["id"]),
        source_id=row.get("source_id", ""),
        doc_type=row.get("doc_type", ""),
        section_id=row.get("section_id"),
        circular_id=row.get("circular_id"),
        effective_from=row.get("effective_from"),
        effective_to=row.get("effective_to"),
        text=row.get("text", ""),
        parent_id=str(row["parent_id"]) if row.get("parent_id") else None,
        score=float(row.get("score", 0.0)),
    )
