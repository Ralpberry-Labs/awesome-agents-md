# AGENTS.override.md (services/payments)

Codex reads this file instead of `AGENTS.md` in this directory. Use it when a directory needs rules that replace, rather than add to, the usual file.

- Payments has its own test runner: `make test-payments` (runs with the PCI test vault).
- Do not modify anything under `crypto/` or `tokenization/`; changes there are made by the security team only.
- Every change needs a human security review; state that in your summary.
