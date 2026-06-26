-- Phase 4: alter corpus_chunks for 1536-dim embeddings, parent-child, FTS, indexes

-- 1. Switch embedding to 1536-dim (column is empty, so DROP+ADD is safe)
ALTER TABLE corpus_chunks DROP COLUMN IF EXISTS embedding;
ALTER TABLE corpus_chunks ADD COLUMN embedding vector(1536);

-- 2. Add parent_id self-reference for parent-child retrieval pattern
ALTER TABLE corpus_chunks
    ADD COLUMN IF NOT EXISTS parent_id UUID REFERENCES corpus_chunks(id) ON DELETE CASCADE;

-- 3. Add full-text search column
ALTER TABLE corpus_chunks ADD COLUMN IF NOT EXISTS text_tsv tsvector;

-- 4. Trigger to keep text_tsv current
CREATE OR REPLACE FUNCTION corpus_chunks_tsv_update()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.text_tsv := to_tsvector('english', COALESCE(NEW.text, ''));
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS tsvectorupdate ON corpus_chunks;
CREATE TRIGGER tsvectorupdate
    BEFORE INSERT OR UPDATE ON corpus_chunks
    FOR EACH ROW EXECUTE FUNCTION corpus_chunks_tsv_update();

-- 5. GIN index for keyword search
CREATE INDEX IF NOT EXISTS corpus_chunks_tsv_idx ON corpus_chunks USING GIN(text_tsv);

-- 6. HNSW index for approximate nearest-neighbour vector search
-- (requires vector extension; 1536-dim is within HNSW's 2000-dim cap)
CREATE INDEX IF NOT EXISTS corpus_chunks_embedding_idx
    ON corpus_chunks USING hnsw(embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
