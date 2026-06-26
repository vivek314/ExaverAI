## ADDED Requirements

### Requirement: Authenticated users can only read their own firm's rows
When querying any tenant table (firms, clients, contacts, documents, etc.) using a JWT-authenticated Supabase client, the result SHALL contain only rows where `firm_id` matches the `firm_id` claim in the JWT. Rows belonging to other firms SHALL NOT appear.

#### Scenario: Firm A user cannot read Firm B's clients
- **WHEN** Firm A's user authenticates and queries the `clients` table via `get_supabase_authed(jwt_a)`
- **THEN** the result contains only clients with `firm_id = firm_a_id` and no clients with `firm_id = firm_b_id`

#### Scenario: Firm B user cannot read Firm A's clients
- **WHEN** Firm B's user authenticates and queries the `clients` table via `get_supabase_authed(jwt_b)`
- **THEN** the result contains only clients with `firm_id = firm_b_id` and no clients with `firm_id = firm_a_id`

#### Scenario: Service-role client bypasses RLS
- **WHEN** `get_supabase()` (service-role) queries `clients`
- **THEN** all rows from all firms are visible — this is expected for admin/internal operations

### Requirement: get_supabase_authed returns an RLS-respecting client
The `get_supabase_authed(jwt: str) -> Client` factory SHALL return a Supabase client initialized with the anon key and the provided user JWT set as the Authorization header. It SHALL NOT be cached (each call returns a fresh client scoped to that JWT).

#### Scenario: Client created with user JWT enforces RLS
- **WHEN** `get_supabase_authed(user_jwt)` is called and used to query a tenant table
- **THEN** only rows matching the user's `firm_id` from the JWT are returned

#### Scenario: Client created without JWT is not returned
- **WHEN** `get_supabase_authed` is called with an empty or invalid JWT string
- **THEN** it raises a `ValueError` before creating the client
