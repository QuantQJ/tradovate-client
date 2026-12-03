# Validation status

Assessment date: 2026-12-02. This document concerns public onboarding and execution correctness fixes;
see the PR/commit containing this file for its exact source revision.

## Release verification

Release versions: **tradovate-client 0.2.2** and **anybroker 0.2.1** (December 2, 2026 CT).

- Local full suites passed: **414** tradovate-client tests and **506** anybroker tests.
- GitHub Actions passed on Python 3.9–3.13 for tradovate-client and 3.10–3.13 for anybroker.
- Ruff lint/format, mypy, isolated wheel/source builds and strict Twine metadata checks passed.
- Published PyPI SHA-256 hashes matched the checked local wheel and source artifacts.
- Fresh environments installed the published packages; dependency checks and offline examples passed. The anybroker install included Tradovate and Alpaca extras, and Alpaca CLI help passed.
- A separate AI code-review agent reviewed the anybroker patch and ran 119 targeted tests. This was not an external human audit or certification. Public patch review and checks are linked below.

Scope: automated tests use simulated broker responses and real local storage. These
release checks placed **no new paper or live trades** and do not establish live-service
reliability, execution quality or trading results. Both packages remain developer previews.

Evidence: [Tradovate main CI](https://github.com/QuantQJ/tradovate-client/actions/runs/47033334840),
[anybroker main CI](https://github.com/QuantQJ/anybroker/actions/runs/47041788392),
[anybroker recovery patch and checks](https://github.com/QuantQJ/anybroker/pull/3),
and [published artifact record](release-artifacts.json).

## Evidence boundaries

| Layer | Status | What it establishes |
| --- | --- | --- |
| Existing tests | Baseline passed | Simulated protocol/adapter behavior before onboarding changes |
| Full suite with examples | 414 tests passed locally on Python 3.12 | Existing behavior plus offline examples, invalid input, explicit confirmation, demo selection, cross-account cancellation refusal and uncertain-outcome reporting |
| Lint and formatting | Checked with Ruff | Static style checks, not trading correctness |
| Type checking | Checked with mypy | Existing source type checks; examples also exercised by tests |
| Package build | Wheel and source archive checked with build/twine | Packaging metadata and artifact generation |
| Clean-install walkthrough | Passed locally on Python 3.12 | Wheel installed into a fresh environment; preview, synthetic strategy and CLI help run with Python isolated mode outside the repository and without Tradovate environment variables |
| Broker-demo order lifecycle | **Not performed in this onboarding work** | No claim of observed broker submission, fills or cancellation |
| Actual-service disconnect/reconnect | **Not performed in this onboarding work** | Simulated reconnect tests are not actual-service evidence |
| Maintainer trading experience | **Maintainer reports live and paper trading with brokers and crypto exchanges used in these projects** | Firsthand usage report; exact versions, venues, order types and dates have not been recorded here |
| Live trading during this review | **Not performed** | No new broker executions or independent live-readiness certification |
| Strategy profitability or comparison benchmark | **Not evaluated** | No claimed trading edge or advantage over other projects |

Tests use fake transports/SDK responses rather than real account credentials. The
new synthetic strategy assumes fills at the next invented price and omits costs,
liquidity and rejection behavior. Passing tests do not establish profitable trading.

## Repeat the software checks

```sh
python -m pip install -e ".[dev]" build twine
pytest -q
ruff check .
ruff format --check .
mypy src --ignore-missing-imports
python -m build
python -m twine check dist/*
python examples/demo.py preview
python examples/offline_strategy.py
```

CI declares additional Python versions. A local Python 3.12 run is not a claim that
all remote CI matrix jobs passed. Use the PR checks for that evidence.

## Release-specific demo-account validation record — pending

Use an account the tester owns and is allowed to automate. Do not run on live funds.
Follow [getting started](getting-started.md), then record the following without secrets:

- Commit/tag, date, OS/Python, broker environment, SDK versions and permissions.
- Read-only account result matches the selected account in Tradovate.
- Exactly one deliberate demo limit submission appears at the broker with matching
  side, contract, quantity, price and request ID.
- A still-working order is cancelled; final broker status is observed. Record any
  fill/cancel race separately instead of treating a request acknowledgment as completion.
- A deliberately filled demo order matches broker positions and fills. Clean up
  the demo position explicitly in Tradovate and record the resulting flat state.
- Where streaming is supported, disconnect/reconnect and verify state reconciliation
  against the broker; do not deliberately blind-resend an uncertain order.
- Restart behavior and the default in-memory deduplication limitation are understood.
- Another account's order cannot be cancelled by the example's selected-account command.

The maintainer's previous live/paper usage is separate from this repeatable release-specific record.

Use statuses **PASS**, **FAIL**, or **NOT RUN** for each, with a short redacted
observation. Keep this section pending until those observations exist.

Type-check tooling is constrained to `mypy>=1.8,<1.19` so the declared Python 3.9 target remains supported. Local verification uses mypy 1.18.2.

## Version 0.2.2 demo-message verification

414 tests passed locally on Python 3.12 after adding specific local refusal messages.
Ruff lint/format, mypy, wheel/source builds and strict Twine checks passed. Offline
examples ran from fresh installed wheels. Broker response bodies remain omitted.
This example change is included in release 0.2.2.

Use the [redacted validation worksheet](demo-validation-record.md) for the pending broker run.
