## ADDED Requirements

### Requirement: keyword_search returns chunks matching full-text query
The `keyword_search(query: str, top_k: int = 10) -> list[Chunk]` tool SHALL:
1. Convert `query` to a `tsquery` using `plainto_tsquery('english', query)`
2. Query `corpus_chunks` using the `text_tsv @@ tsquery` condition
3. Rank results using `ts_rank(text_tsv, tsquery)` descending
4. Filter to `tenant_id IS NULL` (public law only)
5. Return at most `top_k` results as `Chunk` objects with `score = ts_rank` value

#### Scenario: Exact section number match
- **WHEN** `keyword_search("section 16 CGST input tax credit")` is called
- **THEN** chunks from `source_id = "cgst-act-s16"` appear in the results

#### Scenario: Circular number match
- **WHEN** `keyword_search("Circular 183/2022")` is called
- **THEN** chunks with `circular_id = "183/2022"` appear in results

#### Scenario: No match returns empty list
- **WHEN** `keyword_search("xyzzy nonexistent term")` is called
- **THEN** an empty list is returned (no error)
