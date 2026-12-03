# Public onboarding implementation plan

Goal: make the existing library understandable and runnable for Python developers, and assess a credible developer-preview launch.

Architecture: retain the broker library; add standalone examples and task-oriented guides. Offline examples use invented data and never authenticate. Broker examples use only Tradovate demo/paper, require an explicit account, and require an explicit submit action for orders.

Scope: the user approved preparing tradovate-client and anybroker using the onboarding approach in the conversation. Existing Python version floors remain unchanged. No live trades, visibility changes, merges, or social posts are part of verification.

- [x] Record baseline tests.
- [x] Add failing behavioral checks for offline execution, input validation, and demo-only order routing.
- [x] Add runnable offline, account, and explicit demo order/cancel examples with truthful stopping behavior.
- [x] Rewrite the README introduction and route advanced reference material to a separate guide; document prerequisites, expected output, failure recovery, and limitations.
- [x] Add an evidence matrix, pros/cons, launch recommendation, and X/Reddit drafts.
- [x] Run full tests, lint, types, package builds, and clean-install example smoke checks.
- [x] Review the complete changes; prepare draft PRs after verified commits.

Review: an independent reviewer checked both implementations and the pinned adapter. Fixed the missing Windows environment-variable fallback and documented credential precedence. No broker calls were performed.

Verification: full suites, Ruff, mypy, build/twine and isolated wheel-install offline examples passed. Broker-demo validation remains pending; no social posts or visibility changes were made.

Review focus: no ambient credentials in offline mode; no live environment switch; no retry of ambiguous writes; no implication that cancellation closes a filled position; no claim that synthetic examples or mocked tests prove broker execution or profitability.
