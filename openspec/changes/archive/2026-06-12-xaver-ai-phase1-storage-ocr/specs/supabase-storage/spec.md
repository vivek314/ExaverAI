## ADDED Requirements

### Requirement: Documents storage bucket exists
The Supabase project SHALL have a storage bucket named `documents`. The bucket SHALL be private (not publicly accessible).

#### Scenario: Bucket exists and is private
- **WHEN** the Supabase Storage bucket list is inspected
- **THEN** a bucket named `documents` exists with `public = false`

### Requirement: store_file tool uploads and returns path
The `store_file(bytes, metadata) -> file_id` tool SHALL upload raw file bytes to the `documents` bucket under the path `{firm_id}/{client_id}/{filename}` and return that storage path string.

#### Scenario: Successful upload returns path
- **WHEN** `store_file` is called with valid bytes and metadata containing `firm_id`, `client_id`, and `filename`
- **THEN** the file is present in Supabase Storage and the returned string matches the path `{firm_id}/{client_id}/{filename}`

#### Scenario: Upload is firm-scoped by path prefix
- **WHEN** files from two different firms are uploaded via `store_file`
- **THEN** each file's storage path begins with its respective `firm_id`, ensuring path-level isolation

#### Scenario: Duplicate filename is handled
- **WHEN** `store_file` is called twice with the same path
- **THEN** the second call overwrites the first (upsert semantics) and returns the same path without error

### Requirement: store_file validates required metadata
The `store_file` tool SHALL raise a `ValueError` if `firm_id`, `client_id`, or `filename` is missing from the metadata dict.

#### Scenario: Missing firm_id raises error
- **WHEN** `store_file` is called without `firm_id` in metadata
- **THEN** a `ValueError` is raised before any upload is attempted
