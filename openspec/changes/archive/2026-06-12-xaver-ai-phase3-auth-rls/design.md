## Context

All 13 tables exist with RLS enabled and policies written (migration 0006). The policies gate reads/writes using `(auth.jwt() ->> 'firm_id')::uuid`. Until a user's JWT contains a `firm_id` claim, every RLS-protected read returns empty (Postgres treats missing claims as NULL, which never matches a real UUID).

The backend currently uses the service-role key everywhere (`get_supabase()`) — this key bypasses RLS entirely by design. Phase 3 adds a second client factory (`get_supabase_authed`) that takes a user JWT and creates a client that operates under RLS. This is the path all agent tools will use in production.

The Supabase "Custom Access Token" hook (a Postgres function registered in the Supabase dashboard) runs at JWT mint time and injects arbitrary claims. It's the right mechanism for `firm_id` injection — it runs server-side, is invisible to the client, and survives token refresh.

## Goals / Non-Goals

**Goals:**
- `firm_id` is present in every user's JWT after login
- `get_supabase_authed(jwt)` client respects RLS — agents use this path
- `save_document_record` and `resolve_client` tools operate correctly against the tenant-scoped client
- Acceptance test proves firm A user cannot read firm B's rows

**Non-Goals:**
- Full user registration/login API (no `/auth/signup` or `/auth/login` routes — Supabase handles this; the test calls Supabase directly)
- Role-based access control within a firm (admin vs. staff vs. ca) — deferred to Phase 10
- All CRUD tools from §7 — only `save_document_record` and `resolve_client` are needed by Phase 3 agents

## Decisions

**D1: JWT hook as a Postgres function registered via Supabase hook, not a middleware interceptor**
Supabase's "Custom Access Token" hook is the canonical way to add claims. It runs before the JWT is signed, so the claim is cryptographically bound. Alternative: add `firm_id` to the JWT's `user_metadata` at signup — rejected because it requires client-side cooperation and can be spoofed by a crafty user updating their own metadata.

**D2: `get_supabase_authed(jwt: str)` as a per-request factory, not a singleton**
Each request carries a different user JWT. Singleton (`lru_cache`) would leak one user's auth into another request. Per-request factory is stateless and correct. The service-role singleton (`get_supabase()`) stays for admin operations (storage uploads, OCR pipeline) that legitimately bypass RLS.

**D3: `resolve_client` returns the string sentinel `"UNMAPPED"` on no match, not `None` or an exception**
`None` would silently pass through type checks. An exception stops the graph. `"UNMAPPED"` is explicit, matches the agent contract in §6, and routes to a human triage branch without crashing. The Intake agent pattern-matches on this string.

**D4: `save_document_record` inserts into `documents` via service-role, not user JWT**
Document ingestion (the Collection agent) runs server-side with a verified OCR result — it's an internal operation, not a user-facing write. Using service-role avoids RLS complications while the Collection agent is pre-Auth. When Phase 8 (channels + identity) adds inbound webhooks with user context, this can be revisited.

**D5: Acceptance test creates test data via service-role, then reads via user JWT**
The test creates two firms and two users using service-role (bypasses RLS for setup), then calls `supabase.auth.sign_in_with_password` to get real JWTs, then reads `clients` using `get_supabase_authed(jwt)` to prove isolation. No mocking — real Supabase Auth, real JWTs, real RLS enforcement.

## Risks / Trade-offs

**[Risk] JWT hook not triggered until registered in Supabase dashboard** → Mitigation: register via MCP `apply_migration` with the hook SQL; verify by checking `supabase_functions.hooks` table after apply.

**[Risk] Test creates real users in Supabase Auth that persist** → Mitigation: acceptance test cleans up both users after the assertion using `admin.auth.admin.delete_user()` (service-role admin client).

**[Risk] `resolve_client` lookup is case-sensitive on `address`** → Mitigation: normalize `address` to lowercase on insert and on lookup. Add to spec.

**[Risk] `save_document_record` does not update the checklist in Phase 3** → Accepted: checklist update requires `get_checklist` + filing context not yet built. Phase 3 inserts the document row; checklist integration lands in Phase 9.

## Migration Plan

1. Apply `0008_jwt_hook.sql` via Supabase MCP — creates the hook function and registers it
2. Deploy backend (no new Docker image needed — code changes only in mounted/rebuilt image)
3. Run `POST /dev/rls-test` — assertion passes = Phase 3 done
4. Rollback: deregister the hook via `DELETE FROM supabase_functions.hooks WHERE hook_name = 'custom_access_token'`; no data changes to revert
