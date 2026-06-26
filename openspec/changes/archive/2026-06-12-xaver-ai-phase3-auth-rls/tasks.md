## 1. JWT Hook Migration

- [x] 1.1 Create `db/migrations/0008_jwt_hook.sql` — Postgres function `custom_access_token_hook` that looks up `firm_id` from the `users` table for the authenticated user and injects it as a JWT claim; register it as a Supabase custom access token hook via `supabase_functions.hooks`
- [x] 1.2 Apply the migration via Supabase MCP (`apply_migration`)
- [x] 1.3 Verify the hook is registered: query `select * from supabase_functions.hooks` and confirm a row exists for `custom_access_token`

## 2. Authenticated Supabase Client

- [x] 2.1 Add `get_supabase_authed(jwt: str) -> Client` to `backend/app/dependencies.py` — creates a per-request Supabase client using the anon key with the JWT set as the Authorization bearer token; raises `ValueError` if `jwt` is empty or None

## 3. DocMeta Schema and save_document_record Tool

- [x] 3.1 Create `backend/app/schemas/document.py` — `DocMeta` Pydantic model with fields: `firm_id: UUID`, `client_id: UUID`, `doc_type: str`, `period: str | None = None`, `storage_path: str`, `ocr_confidence: float | None = None`, `extracted_fields: dict = {}`, `status: str = "received"`
- [x] 3.2 Create `backend/app/tools/crud.py` with `save_document_record(meta: DocMeta) -> UUID`:
  - Use service-role client (`get_supabase()`)
  - Upsert on `storage_path` (return existing `id` if duplicate)
  - Return the `id` UUID of the inserted/existing row

## 4. resolve_client Tool

- [x] 4.1 Implement `resolve_client(channel: str, address: str) -> str` in `backend/app/tools/crud.py`:
  - Normalize `address` to lowercase before lookup
  - Query `contacts` table where `channel = channel AND address = normalized_address`
  - Return `client_id` UUID string if found, `"UNMAPPED"` if not

## 5. Acceptance Route

- [x] 5.1 Add `POST /dev/rls-test` to `backend/app/routers/dev.py`:
  - Create Firm A + Firm B (service-role insert into `firms`)
  - Create a Supabase Auth user for each firm via `admin.auth.admin.create_user`
  - Insert corresponding rows in `users` table (service-role)
  - Insert one `clients` row for each firm (service-role)
  - Sign in as User A → get JWT A; sign in as User B → get JWT B
  - Query `clients` via `get_supabase_authed(jwt_a)` → assert only Firm A's client returned
  - Query `clients` via `get_supabase_authed(jwt_b)` → assert only Firm B's client returned
  - Clean up: delete both auth users, both `users` rows, both `clients` rows, both `firms` rows (service-role)
  - Return `{"rls_enforced": true, "firm_a_sees_firm_b": false, "firm_b_sees_firm_a": false}`

## 6. Rebuild and Verify

- [x] 6.1 Rebuild backend Docker image: `docker compose -f infra/docker-compose.yml build backend`
- [x] 6.2 Start the stack: `docker compose -f infra/docker-compose.yml up -d`
- [x] 6.3 Call `POST /dev/rls-test` — verify response: `{"rls_enforced": true, "firm_a_sees_firm_b": false, "firm_b_sees_firm_a": false}`
- [x] 6.4 Call `save_document_record` end-to-end: upload a file via `POST /dev/ocr-test`, take the returned `file_id`, construct a `DocMeta`, call `save_document_record` — verify a row is present in `documents` with the correct `storage_path`
- [x] 6.5 Call `resolve_client` with a known contact and with an unknown address — verify correct `client_id` and `"UNMAPPED"` respectively
