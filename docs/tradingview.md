# TradingView alerts to Tradovate

`tradovate-webhook` receives TradingView alerts and places the orders they
describe. It is included from version 0.3.0 and needs no extra packages.

It starts in dry-run mode: alerts are checked and recorded, and no order is sent.

## 1. Create the settings file

Run `tradovate-webhook secret` to generate a secret, then save this as `webhook.json`:

```json
{
  "secret": "paste the generated secret",
  "env": "demo",
  "account": "your exact account name",
  "credential_path": "/path/to/your/tradovate-key.json",
  "state_path": "/path/to/webhook-state.db",
  "symbols": {"MNQ1!": "the exact Tradovate contract name"},
  "dry_run": true
}
```

The file holds the secret, so run `chmod 600 webhook.json`.

`symbols` translates a TradingView chart symbol into one Tradovate contract.
Continuous symbols such as `MNQ1!` must be listed. The contract is never guessed
or rolled for you: update this file at each roll.

Check the sign-in, account and contract names. This sends no order:

```sh
tradovate-webhook check --config webhook.json
```

## 2. Start it

```sh
tradovate-webhook serve --config webhook.json
```

It listens on `127.0.0.1:8080` and runs until you press Ctrl-C. TradingView only
sends to a public address on port 80 or 443, so put an HTTPS reverse proxy or
tunnel in front, forwarding to `/tradingview`. Add the proxy's own address to
`trusted_proxies`, for example `["127.0.0.1"]`, and have it append the real sender
to `X-Forwarded-For`. Senders other than TradingView's published addresses are
refused; set `allow_ips` if TradingView changes them.

## 3. Create the alert

Set the webhook URL to `https://your-host/tradingview`. For a strategy, use this
as the alert message:

```json
{
  "secret": "the same secret",
  "id": "my-strategy {{ticker}} {{strategy.order.id}} {{timenow}}",
  "action": "{{strategy.order.action}}",
  "symbol": "{{ticker}}",
  "qty": "{{strategy.order.contracts}}"
}
```

| Field | Meaning |
|---|---|
| `id` | Required. Identifies this alert. The same id is never sent twice, so it must differ for each new signal. |
| `action` | `buy`, `sell` or `close`. |
| `symbol` | A Tradovate contract name, or a name listed in `symbols`. |
| `qty` | Required for buy and sell. Whole contracts. |
| `price` | Optional. Makes it a limit order. |
| `stop_price` | Optional. Makes it a stop order, or a stop-limit with `price`. |

With neither price it is a market order. Any other field is refused, so an
unsupported `stop_loss` cannot be silently ignored.

`close` exits the whole position in that contract using Tradovate's liquidate
endpoint, which also cancels working orders in it. If the account holds none,
nothing is sent.

An accepted order is not a fill, so a `close` that comes right after an entry waits
for the position to show, up to `fill_wait` seconds after the entry was sent. The
default is 10; add `"fill_wait"` to the settings file to change it. Later alerts wait
behind it. If no position shows in that time, nothing is sent.

## 4. Read the outcomes

```sh
tradovate-webhook log --config webhook.json
```

| State | Meaning |
|---|---|
| `dry_run` | Recorded only. |
| `sent` | Tradovate returned an order id. This is not a fill. |
| `failed` | Refused, or never reached Tradovate. |
| `unknown` | It may have reached Tradovate. Check the account. It is never resent. |
| `not_sent` | The program stopped before sending it. |
| `nothing_to_close` | The account held no position in that contract. |
| `not_closed` | An order sent just before had not filled in time, so there was nothing to close. It may still fill. Check the account. |

To send orders, set `dry_run` to `false` and restart. Start with `env` set to `demo`.

## Limits

- There are no position, loss or trading-hours limits. Set those in Tradovate.
- Alerts are placed one at a time. If Tradovate asks the client to wait, a queued
  market order goes out later than its signal.
- Stopping the program does not cancel orders or close positions.
- Use one running program per `state_path`.
- Automated tests use simulated broker responses. No order has been placed on a
  real Tradovate demo or live account in testing this feature.
