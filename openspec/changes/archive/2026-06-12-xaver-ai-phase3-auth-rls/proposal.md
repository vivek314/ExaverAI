## Why

The schema and RLS policies exist but are inert: RLS uses `auth.jwt() ->> 'firm_id'` which requires a custom JWT claim, and no code yet reads or writes tenant data through the backend. Phase 3 wires these together — real Supabase Auth users, the JWT hook that embeds `firm_id`, and the first CRUD tools — so every phase from here can build on a verified multi-tenant foundation.

## What Changes

- Add Supabase custom access token hook (Postgres function) that injects `firm_id` into the JWT at login
- Add `save_document_record(DocMeta) -> doc_id` tool — insert into `documents`, update checklist
- Add `resolve_client(channel, address) -> client_id | UNMAPPED` tool — lookup in `contacts`, UNMAPPED if not found
- Add `POST /dev/rls-test` acceptance route — creates two firms + users, logs in as each, proves cross-firm reads return empty (RLS enforced)
- Add Supabase anon client (JWT-authenticated) alongside existing service-role client in `dependencies.py`

## Capabilities

### New Capabilities
- `supabase-auth-jwt-hook`: Custom access token hook that reads `firm_id` from the `users` table and injects it as a JWT claim on every login
- `document-record-crud`: `save_document_record` tool — insert document metadata into `documents`, mark checklist item satisfied
- `client-identity-resolution`: `resolve_client` tool — lookup contact by channel+address, return `client_id` or the sentinel `UNMAPPED`
- `rls-tenant-isolation`: RLS is provably enforced — authenticated users can only read rows belonging to their firm

### Modified Capabilities
- `supabase-schema`: `users` table now has a trigger/hook dependency for JWT claim injection (no schema column changes)

## Impact

- New migration: `0008_jwt_hook.sql` — Postgres function + Supabase hook registration
- New files: `backend/app/tools/crud.py`, `backend/app/schemas/document.py`
- Updated: `backend/app/dependencies.py` — add `get_supabase_authed(jwt: str)` factory for RLS-respecting client
- Updated: `backend/app/routers/dev.py` — add `POST /dev/rls-test`
- No changes to OCR service, extraction tools, or existing routes
- Supabase dependency: `supabase-py` already present; hook registered via MCP
