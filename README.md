# tradovate-client

[![PyPI](https://img.shields.io/pypi/v/tradovate-client)](https://pypi.org/project/tradovate-client/)
[![CI](https://github.com/QuantQJ/tradovate-client/actions/workflows/ci.yml/badge.svg)](https://github.com/QuantQJ/tradovate-client/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)


Build Python applications that read Tradovate accounts, stream market data, and submit orders.

**Developer preview.** Start offline, then validate in your own broker demo account.
The examples are educational. This is execution infrastructure; no profitable strategy,
production-readiness certification, or performance advantage is established here.

**Free and open source (MIT).** Use, modify and share the library under its license.
There is no library subscription or paid setup requirement. Your broker may charge
for API access, market data and trading.

New to the project? [Start here](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/start-here.md) explains which library to choose,
what to run first and what each example actually does.

## Who this helps

Python developers building their own trading tools who want to spend less time on
broker integration. You still choose the strategy, data source, account permissions,
and operating limits.

- Reuse authentication, token renewal, time-penalty handling, REST payloads and WebSocket plumbing.
- Inspect account state, orders, fills and fees through one Python package.
- Handle uncertain submissions explicitly instead of blindly repeating an order.
- Turn TradingView alerts into orders with the `tradovate-webhook` command ([guide](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/tradingview.md)).
- Use a standard-library REST client; install the optional socket dependency only when needed.

Choose [anybroker](https://github.com/QuantQJ/anybroker) when you need a shared interface across brokers.

## Install the library

```sh
python -m pip install tradovate-client==0.3.0
# Optional streaming support:
python -m pip install "tradovate-client[socket]==0.3.0"
```

The package installs the library. To run the repository examples, follow the clone
walkthrough below, which selects the matching release tag.

## First run: no account or credentials

Requires Git and Python 3.9+. Python 3.12 is the documented walkthrough environment.
Run these commands from a terminal:

```sh
git clone --branch v0.3.0 https://github.com/QuantQJ/tradovate-client.git
cd tradovate-client
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python examples/demo.py preview
python examples/offline_strategy.py
```

Windows: create the environment with `py -3.12 -m venv .venv`, then activate it with
`.venv\Scripts\Activate.ps1` in PowerShell. Subsequent `python` commands are the same.

`preview` prints JSON with `"mode": "offline"`, `"submitted": false`, and an order
for the invented symbol `SYNTHETIC`. It does not authenticate or contact a broker.
The strategy demo processes five invented prices: an assumed buy at 102, an assumed
sell at 98, and a final position of zero. This deliberately unprofitable sequence
shows signal → order → assumed fill → position transitions, without a returns claim.

## Next: read a demo account, then try one demo order

Follow the [step-by-step guide](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/getting-started.md) for credentials, required
API access, expected output, account selection, an explicit one-contract demo limit
order, cancellation, and troubleshooting. All supplied broker commands are fixed to
Tradovate demo/paper. They have no live switch.

A demo limit order can fill immediately. Exiting a script does not cancel a working
order or close a position. Cancellation requests are not proof that an order did not fill.

## What is verified

The automated suite uses simulated broker responses. New examples cover offline
operation, invalid inputs, explicit submission confirmation, account filtering and
synthetic strategy transitions. **The maintainer reports live and paper trading with the brokers and crypto
exchanges used in these projects. These automated checks do not independently
verify that history or every adapter/order type.** See [validation status](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/validation.md)
for the exact evidence and the remaining broker-demo procedure.

Synchronous/threaded client; no async client or market replay. Applications must implement strategy rules, position/risk limits, persistence and operational monitoring.

## Guides and reference

- [Getting started and troubleshooting](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/getting-started.md)
- [Comparison with alternatives](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/comparisons.md)
- [Detailed API reference](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/api-reference.md)
- [Evidence and broker-demo validation](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/validation.md)
- [Who should use this, tradeoffs and alternatives](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/docs/positioning.md)
- [Contributing](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/CONTRIBUTING.md) · [Changelog](https://github.com/QuantQJ/tradovate-client/blob/v0.3.0/CHANGELOG.md)

## Development

```sh
python -m pip install -e ".[dev]"
pytest -q
ruff check .
ruff format --check .
mypy src --ignore-missing-imports
```

For reproducibility, use a reviewed release tag or commit rather than tracking `main`
in a deployed application. The clone walkthrough uses the versioned source and examples.

## Feedback

- Bug reports: please [open an issue](https://github.com/QuantQJ/tradovate-client/issues/new) with the package version, demo or live environment, and the call that failed. Do not paste API keys, tokens or account numbers.
- Requests for endpoints or streaming features that are missing are welcome as issues.
- Pull requests are welcome; for anything larger than a fix, open an issue first.

## License and support

MIT. Not affiliated with any broker or exchange. Report reproducible software issues
through [GitHub Issues](https://github.com/QuantQJ/tradovate-client/issues), including your version,
Python version, environment and a redacted traceback. Never include passwords, API
secrets, access tokens or account-identifying logs. Account access and rejected trading
permissions need the broker's support. No support response time is promised.

Current [release verification](docs/validation.md), [request-limit guidance](docs/rate-limits.md), and [first-run feedback form](https://github.com/QuantQJ/tradovate-client/issues/new?template=first-run.yml).
