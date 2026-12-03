# From installation to a demo-account operation

Start with the offline commands in the [README](../README.md). They require no API
access, market-data purchase, or credentials. Run all commands below from the cloned
repository with its virtual environment active.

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


## Prerequisites for connected operations

You need your own Tradovate API access and a demo account accessible with your key.
API access is separate from merely having the Tradovate app or a simulation login.
See the [official access requirements](https://tradovate.zendesk.com/hc/en-us/articles/4408927027987-How-Do-I-Get-Access-to-the-Tradovate-API)
and [API documentation](https://api.tradovate.com/). Eligibility, subscriptions and
market-data entitlements depend on the account. Check them with Tradovate; this
package does not bypass them. Do not assume a prop/evaluation account permits API automation.


Store your credential JSON **outside the repository**, for example at
`~/.config/tradovate/demo.json`. Create the directory and file in your editor;
replace every placeholder with your own issued values:

```json
{
  "name": "YOUR_USERNAME",
  "password": "YOUR_API_PASSWORD",
  "appId": "YOUR_APP_ID",
  "appVersion": "1.0",
  "deviceId": "YOUR_STABLE_DEVICE_UUID",
  "cid": 0,
  "sec": "YOUR_API_SECRET"
}
```

`cid: 0` is a placeholder, not a supplied client ID. Follow your broker's API-key
instructions for the password and identifiers. Keep the same device ID for this
installation. On macOS/Linux, restrict file permissions:

```sh
chmod 600 ~/.config/tradovate/demo.json
```

The client checks file permissions; the connected credential-file walkthrough has
not been verified on Windows. If permission checking rejects your Windows file,
use the individual environment variables below. The same variables are accepted by
anybroker's Tradovate adapter. Do not paste secrets into issues, screenshots or shell
history. The following PowerShell example prompts for sensitive values instead of
putting their literal contents in command history:

```powershell
Remove-Item Env:TRADOVATE_CREDENTIALS -ErrorAction SilentlyContinue
$env:TRADOVATE_NAME = Read-Host 'Tradovate username'
$env:TRADOVATE_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'API password' -AsSecureString)).Password
$env:TRADOVATE_APP_ID = Read-Host 'Issued app ID'
$env:TRADOVATE_APP_VERSION = '1.0'
$env:TRADOVATE_DEVICE_ID = Read-Host 'Stable device UUID'
$env:TRADOVATE_CID = Read-Host 'Issued client ID'
$env:TRADOVATE_SEC = [System.Net.NetworkCredential]::new('', (Read-Host 'API secret' -AsSecureString)).Password
python examples/demo.py account --account YOUR_DEMO_ACCOUNT
```

When using these variables, **omit `--credential-path` from every command** and
unset `TRADOVATE_CREDENTIALS`: either file setting takes precedence over individual
variables. The password and secret are plaintext in this process's environment;
close the shell after use. This PowerShell setup is documented but has not been
executed on Windows during this release preparation.

## Read the selected account

Replace `YOUR_DEMO_ACCOUNT` with its exact account name or ID:

```sh
python examples/demo.py account --account YOUR_DEMO_ACCOUNT --credential-path ~/.config/tradovate/demo.json
```

Expected: a DEMO label on stderr, then JSON such as
`{"account": "YOUR_DEMO_ACCOUNT", "positions": 0, "working_orders": 0}` on stdout.
Counts come from the selected account. Nonzero counts are not an error. This command
reads account state; it does not submit, cancel or liquidate orders.

## Submit one limit order in demo

Use an otherwise empty demo account and inspect it in Tradovate first. The example
refuses submission if it sees a position or a working order in that account. This
is a preflight check, not a lock against another application trading simultaneously.
Choose an exact unexpired contract and a valid limit price/tick increment using the
broker's instrument information. The example does not select or roll contracts.
`SYNTHETIC` from the offline run is not a tradable contract.

The following is a command template: replace every uppercase placeholder before
running it. It submits one contract, and a marketable limit can fill immediately.

```sh
python examples/demo.py submit --account YOUR_DEMO_ACCOUNT --credential-path ~/.config/tradovate/demo.json --symbol EXACT_CONTRACT --side Buy --price YOUR_LIMIT_PRICE --request-id UNIQUE_REQUEST_ID --confirm-demo
```

Expected on success: JSON with `"submitted": true` and an order ID (inside `reply`
for tradovate-client). Acceptance is not proof of a fill. Inspect the order and
position in Tradovate. Use a new request ID for a genuinely new intent; a request ID
is not a guarantee that repeating a command is safe across process restarts.

## Cancel a still-working order

```sh
python examples/demo.py cancel --account YOUR_DEMO_ACCOUNT --credential-path ~/.config/tradovate/demo.json --order-id ORDER_ID --confirm-demo
```

Expected: `cancel_requested` and `confirmed_cancelled: false`. The example issues a
request, then exits. Confirm the final order status in Tradovate. A fill may race the
cancel. **Cancelling an order does not close a filled position.** Manage any remaining
demo position through Tradovate; the examples never automatically liquidate accounts.
An order outside the selected account's current working-order list is refused.

## How the offline algorithm works

`python examples/offline_strategy.py` feeds invented prices `[99, 101, 102, 99, 98]`
through a long/flat rule: target one contract above 100, otherwise zero. An order is
created only when the target differs from the current simulated position. Assumed
fills occur on the next sample, never on the signal's sample. A final signal with
no later sample remains pending. There is no broker connection, price feed,
commission, slippage, liquidity, rejection model, or credible performance estimate.

To turn this into an unattended trading application, you still need a real data
source, risk limits, fill-driven position state, durable order intent, restart
reconciliation, stale-data handling and monitoring. Do not connect this toy fill
model directly to a live account.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| Import fails | Activate the virtual environment and repeat the install command in the README. |
| Missing Tradovate dependency in anybroker | Install `.[tradovate]` in the active environment. |
| Credential/permission error | Check the explicit path, required fields and private file permissions. |
| Account not found | Use the exact demo account name/ID and confirm this key can access it. |
| Authentication penalty or captcha | Wait as instructed; resolve captcha in Tradovate. Do not repeatedly restart authentication. |
| Refused submission | Check existing positions/orders, exact contract, tick size, account permissions and broker rejection details. |
| Outcome UNKNOWN | Inspect broker orders and fills; do not resend blindly. The example makes no application-level retry. |
| Cancel refused | The order may have filled, finished, or belong to another account. Inspect the broker before acting. |
| No market data | Check the relevant data entitlement; order access and data access are separate concerns. |

Console errors omit raw broker bodies to avoid exposing account details. For deeper
local debugging, use the library exceptions described in the API reference, and
redact credentials and account identifiers before sharing a report.
