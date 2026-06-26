## ADDED Requirements

### Requirement: validate_gstin checks format and checksum deterministically
The `validate_gstin(gstin: str) -> bool` tool SHALL validate a GSTIN string without any LLM or network call. It SHALL enforce:
1. Exactly 15 characters.
2. Characters 1–2: two-digit state code (`01`–`38`).
3. Characters 3–12: valid PAN format (5 uppercase letters + 4 digits + 1 uppercase letter).
4. Character 13: entity code (`1`–`9` or `A`–`Z`).
5. Character 14: `Z` (currently always Z per GST spec).
6. Character 15: check digit computed via the GSTIN Luhn-variant algorithm.

#### Scenario: Valid GSTIN returns True
- **WHEN** `validate_gstin("27AABCU9603M1ZX")` is called
- **THEN** it returns `True`

#### Scenario: Wrong length returns False
- **WHEN** `validate_gstin("27AABCU9603M1Z")` is called (14 chars)
- **THEN** it returns `False`

#### Scenario: Invalid state code returns False
- **WHEN** `validate_gstin("99AABCU9603M1ZX")` is called (state code 99 does not exist)
- **THEN** it returns `False`

#### Scenario: OCR-garbled character (O instead of 0) returns False
- **WHEN** `validate_gstin("27AABCU96O3M1ZX")` is called (letter O at position 10)
- **THEN** it returns `False` (PAN digit position must be a digit)

#### Scenario: Wrong check digit returns False
- **WHEN** `validate_gstin("27AABCU9603M1ZY")` is called (last char Y instead of correct check digit)
- **THEN** it returns `False`

### Requirement: validate_gstin is case-insensitive for alphabetic characters
The tool SHALL normalize input to uppercase before validation so that lower-case OCR output (e.g. `"27aabcu9603m1zx"`) is handled correctly.

#### Scenario: Lowercase input is accepted if otherwise valid
- **WHEN** `validate_gstin("27aabcu9603m1zx")` is called
- **THEN** it returns `True` (same result as the uppercase form)
