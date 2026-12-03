# Start here

These are free Python libraries for people building their own trading tools.
You can inspect, modify and share the code under the MIT license. No paid setup
service is required. Broker API access, data and trading fees are separate.

## Before you install for a connected account

Offline examples need no account, API subscription or market data.
For connected Tradovate use, its [official access page](https://tradovate.zendesk.com/hc/en-us/articles/4408927027987-How-Do-I-Get-Access-to-the-Tradovate-API)
currently lists a live account holding more than $1,000, the CME Information License
Agreement, an API Access add-on subscription, and API-key generation. Checked December 2,
2026 CT; confirm the requirements and current charges with Tradovate before paying.
The libraries are free; broker API access and market-data permissions are separate
requirements. Confirm data entitlement for the stream you intend to use. An app login
or demo login alone does not establish API eligibility. If you use a prop/evaluation
account, ask the firm and broker whether that specific account permits API automation.
Then use a demo account your key can access for the walkthrough. Alpaca has its own
paper-account setup; the Tradovate requirements do not apply to Alpaca.


## Which library should I choose?

| What you want | Start with |
| --- | --- |
| Tradovate orders, account updates or streaming market data | [tradovate-client](https://github.com/QuantQJ/tradovate-client) |
| A shared Python order interface for Tradovate, IBKR, Alpaca and CCXT venues | [anybroker](https://github.com/QuantQJ/anybroker) |
| To explore before connecting an account | The offline examples in either repo |
| A no-code trading app | These libraries require Python; see [alternatives](comparisons.md) |

Start with one repository. You do not need to clone both. anybroker installs its
pinned Tradovate dependency when you install its `tradovate` extra.

## Your first successful run

1. Follow the installation commands in the [README](../README.md).
2. Run `python examples/demo.py preview`. Look for `"mode": "offline"` and
   `"submitted": false`. This constructs an example order without sending it.
3. Run `python examples/offline_strategy.py`. It uses five invented prices to
   demonstrate how a signal becomes an order and an assumed fill changes position.
4. Read [the demo-account guide](getting-started.md) when you want to connect.
   Start with its account-reading command before submitting an order.

Run commands in your terminal from the cloned repository, not inside Python's
`>>>` prompt. You can close a Python prompt with `exit()`.

The offline examples need no broker account or credentials. The connected example
is specifically for Tradovate demo, including in anybroker. Other adapters have
[API examples](api-reference.md), but do not yet have equivalent beginner walkthroughs.

## What the words mean

| Term | Meaning here |
| --- | --- |
| Offline | No broker connection; invented inputs only |
| Demo/paper | A broker's simulation environment, requiring its own access |
| Order | A request to trade; submitting it does not establish that it filled |
| Fill | The broker reports that all or part of an order traded |
| Position | What the account currently holds |
| Unknown outcome | The request may have reached the broker, but no reliable result came back |
| Reconciliation | Comparing your application's records with broker orders, fills and positions |

An unknown outcome needs investigation before resending. A restart does not prove
an earlier order failed. A cancellation request is also not proof of cancellation;
check the broker's final state. See the [recovery details](api-reference.md).

## If installation gets stuck

- **Python command missing:** install Python 3.12 from [python.org](https://www.python.org/downloads/),
  reopen your terminal and retry. It is the version used for the local walkthrough.
- **Git command missing:** install Git from [git-scm.com](https://git-scm.com/downloads),
  then reopen your terminal.
- **PowerShell blocks environment activation:** use the environment's Python directly.
  From the repository, after `py -3.12 -m venv .venv`, run:

  ```powershell
  .\.venv\Scripts\python.exe -m pip install -e .
  .\.venv\Scripts\python.exe examples/demo.py preview
  .\.venv\Scripts\python.exe examples/offline_strategy.py
  ```

  Use that same Python path in later commands. No execution-policy change is needed.
  These Windows instructions have not been executed in this review.
- **Import fails:** use the same Python for installation and execution. On macOS/Linux,
  `.venv/bin/python -m pip install -e .` and `.venv/bin/python examples/demo.py preview`
  avoid relying on shell activation.
- **Account or credential error:** use the [connected troubleshooting table](getting-started.md#troubleshooting).

## Bring your own strategy

The example is an educational starting point, not a backtester or a ready-to-run
live bot. Your strategy decides what trade it wants; the library communicates with
the broker. A deployed application also needs a data source, position limits,
fill-driven state, restart handling and monitoring. The default anybroker submission
registry does not survive a restart.

## Get help or improve the project

Open an issue in this repository with your OS, Python version, package version or
commit, the step that failed and redacted error output. Never include credentials
or account-identifying logs. Documentation corrections and reports of confusing
steps are useful contributions; you do not need to implement a new broker adapter.
See [contributing](../CONTRIBUTING.md) and [what has been verified](validation.md).
