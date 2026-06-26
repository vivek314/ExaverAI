## ADDED Requirements

### Requirement: rerank merges and reorders chunks by cross-encoder relevance
The `rerank(query: str, chunks: list[Chunk], top_k: int = 5) -> list[Chunk]` tool SHALL:
1. Deduplicate input chunks by `id` using Reciprocal Rank Fusion (RRF, k=60) to produce a merged ranked list
2. Score each unique chunk using a local cross-encoder model (`cross-encoder/ms-marco-MiniLM-L-6-v2`) against `query`
3. Return the top `top_k` chunks sorted by descending cross-encoder score, with `score` updated to the cross-encoder logit

#### Scenario: Reranked results reflect semantic relevance
- **WHEN** `rerank("ITC timing mismatch", chunks)` is called with 10 mixed chunks
- **THEN** the top result is the chunk most directly about ITC timing mismatches

#### Scenario: Deduplication removes duplicate ids
- **WHEN** the same chunk id appears in both vector and keyword results
- **THEN** it appears only once in the reranked output

#### Scenario: top_k limits output size
- **WHEN** 15 chunks are passed and `top_k=5`
- **THEN** exactly 5 chunks are returned

### Requirement: Cross-encoder model is loaded once at startup
The cross-encoder model SHALL be loaded into memory once (module-level singleton) and reused across calls. Loading on every `rerank()` call is a correctness failure (startup cost, not per-call cost).

#### Scenario: Model loaded at import time
- **WHEN** `from app.tools.retrieval import rerank` is executed
- **THEN** the cross-encoder model is loaded into memory without error
