## MODIFIED Requirements

### Requirement: users table links Supabase Auth to firm membership
The `users` table SHALL have a row for every firm member, with `id` referencing `auth.users(id)`. A custom access token hook function SHALL be registered in Supabase so that `firm_id` is injected into the JWT at login time by looking up the user's row in this table.

#### Scenario: User row exists for authenticated user
- **WHEN** a user is created in Supabase Auth and a corresponding row is inserted into `users`
- **THEN** the user can log in and their JWT contains `firm_id`

#### Scenario: users table has correct foreign key constraint
- **WHEN** a row is inserted into `users` with an `id` that does not exist in `auth.users`
- **THEN** the insert fails with a foreign key violation
