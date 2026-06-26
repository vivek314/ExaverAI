## ADDED Requirements

### Requirement: DocMeta schema captures document metadata for DB insert
The `DocMeta` Pydantic model SHALL have fields: `firm_id: UUID`, `client_id: UUID`, `doc_type: str`, `period: str | None` (e.g. "2025-10"), `storage_path: str`, `ocr_confidence: float | None`, `extracted_fields: dict` (defaults to `{}`), `status: str` (default `"received"`).

#### Scenario: DocMeta validates required fields
- **WHEN** `DocMeta` is constructed without `firm_id`
- **THEN** a Pydantic `ValidationError` is raised

### Requirement: save_document_record inserts into documents and returns doc_id
The `save_document_record(meta: DocMeta) -> UUID` tool SHALL insert a row into the `documents` table using the service-role Supabase client and return the generated `id` UUID.

#### Scenario: Valid DocMeta produces a documents row
- **WHEN** `save_document_record` is called with a valid `DocMeta`
- **THEN** a row is present in `documents` with matching `firm_id`, `client_id`, `storage_path`, and the returned UUID matches the row's `id`

#### Scenario: Missing required field raises error before insert
- **WHEN** `save_document_record` is called with `DocMeta` missing `storage_path`
- **THEN** a `ValidationError` is raised and no row is inserted

### Requirement: save_document_record is idempotent on storage_path
If a row with the same `storage_path` already exists, `save_document_record` SHALL return the existing row's `id` rather than inserting a duplicate.

#### Scenario: Duplicate storage_path returns existing id
- **WHEN** `save_document_record` is called twice with the same `storage_path`
- **THEN** both calls return the same UUID and only one row exists in `documents`
