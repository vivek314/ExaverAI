## ADDED Requirements

### Requirement: resolve_client maps a contact address to a client_id
The `resolve_client(channel: str, address: str) -> str` tool SHALL look up the `contacts` table for a row matching `channel` and `address` (normalized to lowercase). If found, it SHALL return the `client_id` UUID as a string. If not found, it SHALL return the string sentinel `"UNMAPPED"`.

#### Scenario: Known contact returns client_id
- **WHEN** `resolve_client("whatsapp", "+919876543210")` is called and a matching contact exists
- **THEN** the tool returns the UUID string of the associated client

#### Scenario: Unknown contact returns UNMAPPED
- **WHEN** `resolve_client("email", "unknown@example.com")` is called and no matching contact exists
- **THEN** the tool returns `"UNMAPPED"`

#### Scenario: Address lookup is case-insensitive
- **WHEN** a contact was inserted with address `"Firm@Example.com"` and `resolve_client("email", "firm@example.com")` is called
- **THEN** the tool returns the correct `client_id` (not `"UNMAPPED"`)

### Requirement: resolve_client never guesses or infers a client
The tool SHALL NOT attempt fuzzy matching, similarity scoring, or LLM-based resolution. An exact normalized match is required. Ambiguous or partial matches SHALL return `"UNMAPPED"`.

#### Scenario: Near-match address returns UNMAPPED
- **WHEN** `resolve_client("whatsapp", "+91987654321")` is called (9 digits instead of 10)
- **THEN** the tool returns `"UNMAPPED"` even if a similar number exists

### Requirement: UNMAPPED result is surfaced to a human triage queue
Callers of `resolve_client` receiving `"UNMAPPED"` SHALL NOT proceed to write document or message records without explicit human confirmation. This is enforced at the agent routing level, not within `resolve_client` itself.

#### Scenario: UNMAPPED sentinel is detectable by callers
- **WHEN** `resolve_client` returns `"UNMAPPED"`
- **THEN** the return value equals the string `"UNMAPPED"` (exact, case-sensitive) so callers can `if result == "UNMAPPED"` without ambiguity
