# AGENTS.md

Payments ledger service. Handles money movement; correctness and auditability come before speed of delivery.

## Commands
- Test: `./gradlew test`; integration (needs Docker): `./gradlew integrationTest`
- Static analysis: `./gradlew spotbugsMain`; dependency scan: `./gradlew dependencyCheckAnalyze`

## Non-negotiable rules
- Money is `BigDecimal` (or minor-unit `long`) with explicit currency. Never `double` or `float`.
- Ledger entries are append-only. Corrections are new reversing entries; never update or delete rows in `ledger_entries`.
- Every money-moving operation is idempotent with an idempotency key, and runs in a single database transaction.
- Log identifiers, never full account numbers, card numbers or personal data. Use the `Masked` helpers.
- Changes in `ledger/`, `payments/` or `auth/` require a second human reviewer (CODEOWNERS enforces it). Call this out in your summary.

## Agents must not
- Modify database migrations that are already merged.
- Add dependencies without a ticket reference.
- Disable or skip tests, static analysis rules or security checks.
- Access production data or credentials. Use the fixtures in `src/test/resources/`.
