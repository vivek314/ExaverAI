-- Phase 4: RPC functions for keyword and vector search on corpus_chunks

-- Keyword search via tsvector FTS
CREATE OR REPLACE FUNCTION keyword_search_corpus(
    query_text text,
    match_count int DEFAULT 10
)
RETURNS TABLE (
    id uuid,
    text text,
    source_id text,
    doc_type text,
    section_id text,
    circular_id text,
    effective_from text,
    effective_to text,
    parent_id uuid,
    score float
)
LANGUAGE sql STABLE AS $$
    SELECT
        id,
        text,
        source_id,
        doc_type,
        section_id,
        circular_id,
        effective_from::text,
        effective_to::text,
        parent_id,
        ts_rank(text_tsv, plainto_tsquery('english', query_text)) AS score
    FROM corpus_chunks
    WHERE text_tsv @@ plainto_tsquery('english', query_text)
    ORDER BY score DESC
    LIMIT match_count;
$$;

-- Vector search via pgvector cosine similarity
CREATE OR REPLACE FUNCTION vector_search_corpus(
    query_embedding vector(1536),
    match_count int DEFAULT 10
)
RETURNS TABLE (
    id uuid,
    text text,
    source_id text,
    doc_type text,
    section_id text,
    circular_id text,
    effective_from text,
    effective_to text,
    parent_id uuid,
    score float
)
LANGUAGE sql STABLE AS $$
    SELECT
        id,
        text,
        source_id,
        doc_type,
        section_id,
        circular_id,
        effective_from::text,
        effective_to::text,
        parent_id,
        1 - (embedding <=> query_embedding) AS score
    FROM corpus_chunks
    WHERE embedding IS NOT NULL
    ORDER BY embedding <=> query_embedding
    LIMIT match_count;
$$;
