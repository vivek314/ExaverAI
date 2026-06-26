## ADDED Requirements

### Requirement: effective_date_filter removes provisions not in force for a period
The `effective_date_filter(chunks: list[Chunk], period: str) -> list[Chunk]` tool SHALL:
1. Parse `period` as a date in `YYYY-MM` or `YYYY-MM-DD` format (YYYY-MM treated as the last day of that month)
2. Retain only chunks where:
   - `effective_from IS NULL OR effective_from <= period_date`, AND
   - `effective_to IS NULL OR effective_to >= period_date`
3. Chunks with both `effective_from` and `effective_to` as NULL are always retained (undated law)

#### Scenario: Superseded provision is filtered out
- **WHEN** a chunk has `effective_to = "2022-06-30"` and `period = "2023-01"`
- **THEN** that chunk is NOT in the returned list

#### Scenario: Current provision is retained
- **WHEN** a chunk has `effective_from = "2022-12-27"` and `effective_to = NULL` and `period = "2023-01"`
- **THEN** that chunk IS in the returned list

#### Scenario: Undated provision is always retained
- **WHEN** a chunk has both `effective_from = NULL` and `effective_to = NULL`
- **THEN** that chunk is retained for any period

#### Scenario: Invalid period string raises ValueError
- **WHEN** `effective_date_filter(chunks, "not-a-date")` is called
- **THEN** a `ValueError` is raised before any filtering

### Requirement: Citing superseded law is a hard correctness failure
The `effective_date_filter` tool SHALL be called on every retrieval result before it is passed to a drafting or research agent. Skipping this filter is a correctness failure, not a performance optimization.

#### Scenario: Filter is applied before agent sees results
- **WHEN** retrieval results are assembled for the Research agent
- **THEN** all chunks passed to the agent have passed through `effective_date_filter`
