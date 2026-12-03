# Launch readiness and next actions

Current release pair: **tradovate-client 0.2.2 / anybroker 0.2.1**.
This replaces the old 0.2.0 launch checklist. Nothing has been socially posted or
submitted. The libraries remain free MIT developer previews.

## Positioning

Help Python developers connect their strategies to brokers and handle uncertain
submissions deliberately. Lead with the timeout problem and a runnable offline
example, not test counts or a claim to be the best library.

## Evidence and gates

- Release patch merged and published; the patch PR's checks passed before publication.
- Main CI passed for both release commits; see [validation](validation.md).
- 414 / 506 local tests, packaging and clean-install evidence recorded with [artifact hashes](release-artifacts.json).
- Repository docs now distinguish AI code review from a human audit.
- Actual-service demo lifecycle/reconnect/restart: **pending an authorized demo setup and recorded observations**.
- Unfamiliar human first-run test and Windows walkthrough: **pending volunteer participation**.
- Public posts, directory PRs and newsletter submissions: **drafts only**.

## Ready-to-use materials

[Announcement drafts](launch-drafts.md), [onboarding](start-here.md),
[broker validation worksheet](demo-validation-record.md),
[request limits](rate-limits.md), and first-run/bug issue forms.

## Relative schedule

1. Finish repository documentation and release presentation.
2. Record the authorized demo lifecycle, then a separate controlled reconnect and
   persistence restart. Keep NOT RUN where observations are missing.
3. Ask one new user to follow the README without coaching; capture the exact step
   where they stop. A clean virtual environment is not a substitute for a human trial.
4. Recheck live posting rules, edit the drafts in the maintainer's voice, and publish
   only when separately instructed. Space channels apart and answer substantive questions.
5. Use feedback to fix docs before adding another broker. Track completed first runs,
   reproducible reports and documentation fixes; downloads include bots and mirrors.

Do not add exact competitor prices, version rankings, stars or subreddit permissions
without rechecking their primary sources. The original plan's comparison data is
research context, not a permanently verified public claim. See [comparisons](comparisons.md).

## Follow-up engineering

The IBKR adapter wraps archived ib_insync. A migration to ib_async requires a separate
compatibility review and regression cycle; it is not a documentation-only change.
Anyhook needs explicit Python wiring for order-registry persistence in 0.2.1; its
SQLite event journal alone is not that registry. No automatic service restart is
promised to recover queued alerts.

## Announcement boundary

Use “developer preview” and the exact tested scope. Do not promise better returns,
zero duplicates, guaranteed execution, no-cost broker access, or an independent human
audit. Do not include business backtest results beside these library claims.

Social preview artwork: [1280 × 640 PNG](assets/social-card.png), black/teal.
