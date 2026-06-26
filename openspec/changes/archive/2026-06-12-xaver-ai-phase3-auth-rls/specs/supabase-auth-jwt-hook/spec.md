## ADDED Requirements

### Requirement: Custom access token hook injects firm_id into JWT
A Postgres function SHALL be registered as a Supabase "Custom Access Token" hook. On every JWT mint (login or token refresh), the hook SHALL look up the authenticated user's `firm_id` from the `users` table and add it as a top-level claim `firm_id` (UUID string) in the JWT's `claims` object.

#### Scenario: Logged-in user's JWT contains firm_id
- **WHEN** a user authenticates via `supabase.auth.sign_in_with_password`
- **THEN** the decoded JWT payload contains `firm_id` equal to the UUID in the `users` table for that user

#### Scenario: JWT hook is a no-op for users not in the users table
- **WHEN** a user exists in `auth.users` but has no row in the `users` table (e.g. service account)
- **THEN** the hook returns the event unchanged (no error, no `firm_id` claim added)

### Requirement: firm_id claim is present on token refresh
The `firm_id` claim SHALL be present on refreshed tokens, not just the initial login token.

#### Scenario: Refreshed token retains firm_id
- **WHEN** `supabase.auth.refresh_session` is called for a user with a valid `firm_id`
- **THEN** the new JWT contains the same `firm_id` as the original
