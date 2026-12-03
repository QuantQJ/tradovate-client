# Tradovate API reference

A Tradovate API client for Python.

```python
from tradovate_client import TradovateClient, Env, Action

client = TradovateClient(Env.DEMO, credential_path="~/my-tradovate-key.json")

print(client.snapshot())
# Read-only first. Order examples below submit to the selected environment.
```

No dependencies. The REST client is standard library only.

What is in it:

- **REST** — accounts, balances and margin, positions, orders, fills, fees and
  round trips, contracts and rolls, every order type, OSO/OCO brackets and
  order strategies.
- **The user socket** — one connection for orders and a streamed account:
  positions, orders, fills and cash without polling. It reconnects and
  re-syncs on its own.
- **Market data** — quotes, depth of market, volume histograms, bars and
  ticks, live and historical.

## Why this one

The following behaviors are implemented here and covered by simulated tests.
They are useful building blocks, not a guarantee of unattended operation or
a claim that other clients lack them.

**Authentication sits out Tradovate's time penalty.** Tradovate throttles
`/auth/accesstokenrequest` by answering **HTTP 200** with no token and
`p-ticket`, `p-time` and sometimes `p-captcha` instead. A client that reads
that as a failure and retries makes the penalty worse, which is how an
unattended session gets locked out. This one waits the `p-time` it was given,
sends the ticket back with the retry, and stops outright on a `p-captcha` —
because a third-party application cannot answer one, and retrying past it only
extends the lockout:

```python
from tradovate_client import TimePenalty, CaptchaRequired

try:
    client.token()
except CaptchaRequired:
    ...  # sign in through Tradovate itself; do not retry
except TimePenalty as exc:
    ...  # still throttled after the retry budget; exc.seconds says how long
```

`errorText` and a `userStatus` of `Closed` or `TemporaryLocked` are surfaced
too, so a login that will never succeed says so rather than being retried.

**Tokens are renewed, not re-requested.** Tradovate rate-limits
`/auth/accesstokenrequest` hard — the demo environment especially — so a client
that authenticates from scratch on every run eventually gets locked out. This
one calls `/auth/renewaccesstoken` once a cached token is within five minutes
of expiring, and only performs a full authentication when it has nothing
usable. Tokens are cached per environment at mode 0600.

**Demo and live cannot be confused.** They are different hosts with different
credentials, so the environment is a property of the client, not a flag on each
call. `env` is required and has no default. A client built for demo has no code
path that reaches the live host, and the two keep separate token files.

**Failures raise.** No call returns a dictionary with an `error` key in it that
a caller might mistake for a result. That mistake places orders.

**There is no default credential path.** The client never guesses where your
credentials are: no path, no file. It does read and write its own token cache
in a default directory (`$XDG_STATE_HOME/tradovate-client`, overridable with
`token_dir=`), which holds a short-lived access token and no credentials.

**Dropped sockets reconnect; uncertain in-flight writes are not replayed.** Both sockets
reopen, authorize with a fresh token and restore themselves: the user socket
takes a new snapshot, the market data socket sends its subscriptions again. A
fill that happened while the connection was down is delivered as a `fill`
event when it returns. The one thing never repeated is a request that was in
flight when the socket died — its caller gets `ambiguous=True` instead,
because an order sent twice is two orders.

**A time penalty is handled on every endpoint, not only on login.** Tradovate
can answer any request with `p-ticket` and `p-time` in place of its usual
reply. That reply means the request was declined, so this waits the time given
and sends the same request once more with the ticket attached, which is what
Tradovate's own FAQ does. A `p-captcha` is never retried.

## Install

```sh
pip install "git+https://github.com/QuantQJ/tradovate-client.git"

# with the websocket extra
pip install "tradovate-client[socket] @ git+https://github.com/QuantQJ/tradovate-client.git"
```

## Credentials

There is no default path. You tell the client where your credentials are, or
you hand them over directly. Four ways, tried in this order:

```python
# 1. pass them in
from tradovate_client import Credentials

client = TradovateClient(
    Env.DEMO,
    credentials=Credentials(
        name="...",
        password="...",
        appId="...",
        appVersion="1.0",
        deviceId="...",
        cid=0,
        sec="...",
    ),
)

# 2. name a file
client = TradovateClient(Env.DEMO, credential_path="/secure/place/key.json")
```

```sh
# 3. name that file in the environment
export TRADOVATE_CREDENTIALS=/secure/place/key.json

# 4. or supply the fields themselves
export TRADOVATE_NAME=... TRADOVATE_PASSWORD=... TRADOVATE_APP_ID=... \
       TRADOVATE_APP_VERSION=1.0 TRADOVATE_DEVICE_ID=... \
       TRADOVATE_CID=... TRADOVATE_SEC=...
```

With none of those the client raises `ConfigError` and lists the options. It
never falls back to a path of its own choosing.

The file holds the seven fields Tradovate's auth endpoint wants:

```json
{
  "name": "your-username",
  "password": "your-password",
  "appId": "your-app-name",
  "appVersion": "1.0",
  "deviceId": "a-stable-uuid-for-this-machine",
  "cid": 0,
  "sec": "your-api-secret"
}
```

Give it mode 600 — the client refuses to read a credential file that other
users can read.

`cid` and `sec` come from Tradovate's API access page. `deviceId` should stay
the same for a given machine.

## Reading the account

```python
client = TradovateClient(Env.DEMO, account="DEMO1234")

client.accounts()  # [Account(...), ...]
client.cash_balance()  # CashBalance(total_cash=..., open_pnl=..., net_liq=...)
client.margin_snapshots()  # initial, maintenance and used margin
client.auto_liqs()  # the risk limits Tradovate holds for the account
client.positions()  # this account's positions only
client.orders()  # every order
client.working_orders()  # working orders across accounts visible to this login
client.fills_for_order(order_id)  # what it actually traded at
client.find_contract("ABCZ6")  # Contract(id=..., name="ABCZ6")
client.suggest_contracts("ABC", 5)  # up to five contracts matching the text
client.roll_contract("ABCZ6")  # the next expiry, as Tradovate names it

snap = client.snapshot()  # one object for a dashboard poller
snap.cash.open_pnl
snap.positions["ABCZ6"].net_pos
snap.is_flat
```

`snapshot()` resolves contract names only for positions actually held, so it
does not pull the full contract list on every poll.

If the login has more than one account and you did not say which, the client
raises instead of taking the first one.

`cash_balance()` reads margin and net liquidation value as well as cash. A
figure Tradovate did not send is `None`, not zero.

`roll_contract` asks Tradovate which contract follows; it works out no month
codes itself, places no order and moves no position.

## Orders

The eight types Tradovate's own `OrderType` lists — `Market`, `Limit`,
`Stop`, `StopLimit`, `TrailingStop`, `TrailingStopLimit`, `MIT` and `QTS`:

```python
client.market(Action.BUY, "ABCZ6", 2)
client.limit(Action.BUY, "ABCZ6", 2, price=20150.25)
client.stop(Action.SELL, "ABCZ6", 2, stop_price=20100.00)
client.stop_limit(Action.SELL, "ABCZ6", 2, price=20095.00, stop_price=20100.00)
client.trailing_stop(Action.SELL, "ABCZ6", 2, stop_price=20100.00)
client.trailing_stop_limit(Action.SELL, "ABCZ6", 2, price=20095.0, stop_price=20100.0)
client.market_if_touched(Action.BUY, "ABCZ6", 2, price=20050.00)
```

Any of them takes `time_in_force`, `expire_time`, `max_show`,
`peg_difference`, `text`, `activation_time`, `client_order_id`,
`custom_tag_50`.

```python
from tradovate_client import TimeInForce

client.limit(Action.BUY, "ABCZ6", 1, price=20150.0, time_in_force=TimeInForce.GTC)
```

### Brackets

An entry with a target and a stop attached, in one call:

```python
client.bracketed_market(
    Action.BUY,
    "ABCZ6",
    1,
    take_profit=20200.00,
    stop_loss=20050.00,
)
```

Both prices are yours. This library does not calculate a stop distance or a
target and never will — that is a trading decision, not a client's job.

For full control, build the legs:

```python
from tradovate_client import OrderType

target = client.bracket_leg(Action.SELL, OrderType.LIMIT, price=20200.0)
stop = client.bracket_leg(Action.SELL, OrderType.STOP, stop_price=20050.0)

client.place_oso(
    action=Action.BUY,
    symbol="ABCZ6",
    qty=1,
    order_type=OrderType.MARKET,
    bracket1=target,
    bracket2=stop,
)

client.place_oco(
    action=Action.SELL,
    symbol="ABCZ6",
    qty=1,
    order_type=OrderType.LIMIT,
    price=20200.0,
    other=stop,
)
```

### Order strategies

An OSO bracket has fixed child prices. A bracket *strategy* is managed by
Tradovate as one unit: its targets and stops are set relative to the entry, it
can scale out over several brackets, and it can trail.

```python
strategy = client.bracket_strategy(
    Action.BUY,
    "ABCZ6",
    2,
    brackets=[
        {"qty": 1, "profit_target": target_1, "stop_loss": stop_1},
        {
            "qty": 1,
            "profit_target": target_2,
            "stop_loss": stop_2,
            "trailing_stop": True,
        },
    ],
)

strategy.status  # 'ActiveStrategy'
client.interrupt_order_strategy(strategy.id)
client.order_strategies()
```

Every number in `brackets` is yours; there is no default bracket. The request
is the one in Tradovate's own example (`orderStrategyTypeId` 2, with `params`
sent as a JSON string). A key this library has not named is passed through
untouched, so a bracket field Tradovate documents can still be sent. For any
other strategy type there is `start_order_strategy`.

## What a trade cost, and what it made

Commission is not the cost. Tradovate reports seven separate charges per fill
and this reads all of them:

```python
client.cost_of_order(4242)
# {'total': 1.22, 'fills': 2, 'fees': 2,
#  'breakdown': {'clearing_fee': 0.14, 'exchange_fee': 0.74,
#                'nfa_fee': 0.04, 'commission': 0.30},
#  'fill_ids': [11, 12]}
```

Round trips come matched by the broker, not reassembled by you:

```python
client.round_trips("ABC")
# [{'id': 7, 'qty': 2, 'buy_price': 20100.0, 'sell_price': 20110.0,
#   'points': 20.0, 'gross': 40.0, 'active': False}]
```

The dollar figure uses the contract's own `valuePerPoint`, fetched from
Tradovate. Supply your own with `value_per_point=`, or pass neither and
`gross` comes back `None` — this library will not invent a multiplier.

```python
pair = client.fill_pairs()[0]
pair.points  # 20.0
pair.gross(2.0)  # 40.0
pair.net(2.0, client.fill_fees())  # gross less both legs' charges

product = client.find_product("ABC")
product.value_per_point, product.tick_size, product.tick_value
```

## Changing and cancelling

```python
client.modify(order_id, price=20160.00)
client.cancel(order_id)
client.cancel_working()  # -> [ids it cancelled]
client.liquidate(contract_id)
client.flatten_all()  # -> {"cancelled": [...], "liquidated": [...]}
```

`flatten_all()` on a live client closes real positions.

## The persistent socket

REST opens a new connection per call and polls for position. The socket holds
one open instead:

```python
from tradovate_client import TradovateClient, TradovateSocket, Env

rest = TradovateClient(Env.DEMO, credential_path="/secure/key.json")

with TradovateSocket(Env.DEMO, client=rest) as stream:
    print(stream.positions())  # from the snapshot, no request
    stream.on("fill", lambda f: print("filled at", f["price"]))
    stream.market("Buy", "ABCZ6", 1)  # no handshake
```

Three things it buys:

- **Orders skip the TLS handshake** — they go over a connection already up.
- **Fill prices are the real ones**, arriving as events rather than inferred.
- **No polling.** One `user/syncrequest` gives a full snapshot and the server
  streams changes after that, reducing polling. Broker request limits still apply.

Full authentication stays on REST, so the socket inherits the renewal
behaviour rather than reimplementing it. Order bodies are built by the same
functions the REST client uses and unset fields are stripped the same way, so
a socket order and a REST order are byte-for-byte identical — and a refusal
raises `OrderRejected` on the socket exactly as it does on REST.

```python
stream.limit("Buy", "ABCZ6", 1, 20150.25)
stream.stop("Sell", "ABCZ6", 1, 20100.00)
stream.stop_limit("Sell", "ABCZ6", 1, 20095.00, 20100.00)
stream.bracketed_market("Buy", "ABCZ6", 1, take_profit=20200.0, stop_loss=20050.0)
stream.bracket_strategy("Buy", "ABCZ6", 1, brackets=[...])
stream.modify(order_id, price=20160.00)
stream.cancel(order_id)
stream.cancel_working()
stream.liquidate(contract_id)

stream.request("contract/find", "name=ABCZ6")  # anything else
```

### The streamed account

```python
stream.positions()  # {'ABCZ6': 2}
stream.working_orders()  # [Order(...), ...]
stream.order(order_id)  # status, size, type and prices on one object
stream.fills_for_order(order_id)
stream.last_fill()  # Fill, with the price Tradovate reported

reply = stream.limit("Buy", "ABCZ6", 1, 20150.25)
done = stream.wait_for_order(reply["orderId"], timeout=30)
done.status  # 'Filled', 'Canceled', 'Rejected', 'Expired' or 'Completed'
```

None of those reads makes a request. `wait_for_order` blocks on the stream
until the order reaches a final status, and raises `TimeoutError` if it is
still live — which says only that it has not finished.

The snapshot covers every account on the login; the socket keeps the one it
is bound to and leaves the others out.

Events you can subscribe to: `fill`, `position`, `order`, `cash`, `props`,
and on every socket `disconnect`, `reconnect` and `error`.

### Handlers can send requests

Handlers run on their own thread, not the one reading the socket. So a
handler can act on what it was told:

```python
def on_fill(fill):
    stream.limit("Sell", "ABCZ6", fill["qty"], your_exit_price(fill))


stream.on("fill", on_fill)
```

A handler that raises does not take the stream down, and a slow one does not
hold up the heartbeat or anyone else's request.

### When the connection drops

```python
stream.on("disconnect", lambda info: ...)  # info['reconnecting']
stream.on("reconnect", lambda info: ...)  # info['attempts']
stream.on("error", lambda exc: ...)  # an attempt failed, or it gave up
```

The socket reopens and takes a new snapshot, which replaces the old state
rather than being merged into it: a position closed while the connection was
down is gone afterwards, and a fill that happened in the gap is delivered as
a `fill` event.

Reconnection stops, and says so through `error`, when a retry cannot help — a
captcha, or credentials that are no longer there. Retrying past a captcha
only extends the penalty.

```python
TradovateSocket(
    Env.DEMO,
    client=rest,
    reconnect=True,  # the default
    reconnect_delays=(1, 2, 5, 10, 30),  # seconds; the last one repeats
    max_reconnects=None,  # None keeps trying
)
```

The delays are this library's default, not Tradovate's. Set your own.

The detail that matters: Tradovate drops a connection idle for 2.5 seconds, so
the client sends a keep-alive every 2 seconds.

Needs `websocket-client`: `pip install "tradovate-client[socket] @ git+https://github.com/QuantQJ/tradovate-client.git"`.

## Market data

Tradovate serves market data from a socket of its own. Same protocol, same
reconnection, and subscriptions that survive it.

```python
from tradovate_client import MarketDataSocket, TradovateClient, Env

rest = TradovateClient(Env.DEMO, credential_path="/secure/key.json")

with MarketDataSocket(Env.DEMO, client=rest) as md:
    md.subscribe_quote("ABCZ6", lambda q: print(q.bid, q.ask, q.last))
    md.subscribe_dom("ABCZ6", lambda book: print(book.bids[0], book.offers[0]))
    md.subscribe_histogram("ABCZ6", lambda h: print(h.base, h.items))

    md.quote("ABCZ6")  # the latest one received, no request
```

A `Quote` has `bid`, `ask`, `last`, their sizes, `volume`, `high`, `low`,
`open`, `settlement` and `open_interest`. Tradovate may leave any of them out
of an update, and one it left out is `None` — never a zero that could be
mistaken for a price.

Each `subscribe_*` returns a handle; `handle.cancel()` ends it. Two handlers
on one contract share one subscription, and the stream stops with the last.

### Bars and ticks

```python
bars = md.bars("ABCZ6", count=100)  # oldest first
bars[-1].close, bars[-1].volume, bars[-1].time

ticks = md.ticks("ABCZ6", count=500)
ticks[-1].price, ticks[-1].size, ticks[-1].bid, ticks[-1].ask
```

Both are one blocking call: subscribe, collect up to Tradovate's
end-of-history marker, cancel, return. Tick packets arrive packed — a base
price and time, with each tick an offset counted in tick sizes — and are
decoded the way Tradovate documents.

Tradovate caps how much one chart request returns and says the cap varies on
purpose. `history` pages through it, following the procedure in their FAQ:

```python
bars = md.history("ABCZ6", since="2026-01-01T00:00:00Z")
```

For a chart that stays live:

```python
chart = md.chart(
    "ABCZ6",
    as_much_as_elements=100,
    on_bar=lambda bar: ...,  # history, then every update
    on_eoh=lambda chart: ...,  # history is loaded; what follows is real time
)

chart.bars()  # everything held, oldest first
chart.cancel()
```

Bars are held by timestamp, so the bar still forming is replaced as it updates
rather than repeated. The bar type, size and unit are `underlying_type=`,
`element_size=` and `element_size_unit=`, with Tradovate's own values in
`ChartType` and `ElementSizeUnit`. You must say how much to load — one of
`as_much_as_elements=`, `closest_timestamp=`, `as_far_as_timestamp=` or
`closest_tick_id=` — and none is assumed.

The socket authorizes with the market data token Tradovate issues beside the
access token, and falls back to the access token when there is none.

What you receive depends on the market data your Tradovate login is entitled
to. A subscription Tradovate refuses raises.

## Errors

```python
from tradovate_client import (
    TradovateError,
    AuthError,
    ThrottledError,
    RequestError,
    ServerError,
    TransportError,
    ConfigError,
    NotFoundError,
    OrderRejected,
    TimePenalty,
    CaptchaRequired,
)

try:
    client.market(Action.BUY, "ABCZ6", 1)
except ThrottledError as exc:
    wait = exc.retry_after  # the server's own advice, when it gives one
except RequestError as exc:
    print(exc.status, exc.endpoint, exc.body)
```

Every exception carries the endpoint, the status and the response body.

### Time penalties

Past a request-rate threshold Tradovate answers with `p-ticket` and `p-time`
instead of the usual reply — on any endpoint, with HTTP 200. Over REST a
`POST` is waited out and sent again with the ticket; over either socket any
request is. You see an exception only when that does not resolve it:

- `TimePenalty` — still throttled after the retry budget. `exc.seconds` is how
  long Tradovate last asked for.
- `CaptchaRequired` — Tradovate wants a human. Never retried.

A penalised `GET` raises `TimePenalty` straight away rather than being
retried: Tradovate documents the ticket going back in the request body, and a
`GET` has none.

### Handling uncertain order submissions

A timeout is not a rejection. If `POST /order/placeorder` times out, the order
may already be working at Tradovate, so repeating it would place a second one.
This client therefore retries only when a retry is safe:

- `GET` carries no side effect, so a network-level failure is retried — up to
  `retries` (2 by default), not indefinitely. A 4xx is not retried: the server
  answered.
- A write is retried only when the failure proves nothing was sent — DNS
  failure, or the connection refused.
- HTTP 429 is retried for any method, within the same limit, because a
  rate-limited request was declined rather than processed. `Retry-After` is
  honoured.

When a write fails ambiguously you get a `TransportError` with
`ambiguous=True`, which means the order state is unknown:

```python
except TransportError as exc:
    if exc.ambiguous:
        # The order may be working. Read before you write.
        for order in client.working_orders():
            ...
```

Pass `client_order_id=` to correlate a submission with broker state. Do not
treat it as a universal exactly-once guarantee: inspect the account and resolve
an uncertain outcome before deciding whether to submit again.

## Order types and their prices

| type | needs |
| --- | --- |
| `Market` | nothing |
| `Limit` | `price` |
| `Stop` | `stop_price` |
| `StopLimit` | `price` and `stop_price` |
| `TrailingStop` | `stop_price` |
| `TrailingStopLimit` | `price` and `stop_price` |
| `MIT` | not checked here |
| `QTS` | not checked here |

The client checks the first six before sending and raises `ConfigError` on a
mismatch. Pass `strict=False` to skip that.

`MIT` and `QTS` are **not** validated: Tradovate marks every price field
optional at the schema level and does not document which one either of those
uses, so this library passes them through and lets Tradovate be the authority
rather than inventing a rule. A refusal comes back as `OrderRejected`.

## Provenance

The enumerations and payload field names in this library are copied from
Tradovate's own published material, not inferred:

- `OrderType` — `tradovate/example-api-trading-strategy`,
  `utils/orderType.js`
- `Action`, `TimeInForce`, and every order field name —
  `tradovate/example-api-csharp-trading`, `services-api/docs/`
  (`PlaceOSO.md`, `PlaceOCO.md`, `ModifyOrder.md`, `CancelOrder.md`,
  `LiquidatePosition.md`, `RestrainedOrderVersion.md`)
- `ChartType`, `ElementSizeUnit`, the market data endpoints and every
  message shape, including the tick packet —
  `tradovate/example-api-js`, `tutorial/WebSockets` (EX-08 to EX-11)
- the market data token (`mdAccessToken`) —
  `tradovate/example-api-trading-strategy`, `endpoints/requestAccessToken.js`
- the bracket strategy request —
  `tradovate/example-api-faq`, `example-code/start-an-order-strategy`
- time penalties on any endpoint, and paging a large chart request —
  `tradovate/example-api-faq`, `docs/HowToHandleRequestLimits.md` and
  `docs/HowToHandleDataSizeLimits.md`
- the balance, margin, risk-limit, contract-maturity and order-strategy
  fields — the same `services-api/docs/` model pages

`tests/test_enums.py` asserts those exact sets, so **a local edit** that
drifts from Tradovate's published values fails the build. It does not fetch
the upstream schema, so it cannot detect a change Tradovate makes
unannounced — for that, re-read the sources above.

## Tests

```sh
pip install -e ".[dev]"
pytest
```

They use a fake transport and a fake clock. No network, no credentials, no
broker account.

## Not here yet

- An async client. This one is synchronous and threaded.
- Market replay.
- Changing risk limits. They can be read, not set.

## Disclaimer

Not affiliated with, endorsed by, or supported by Tradovate. Trading futures
involves risk of loss. This is software, not advice.

## Licence

MIT.
