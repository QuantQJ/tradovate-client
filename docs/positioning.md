# Who benefits, what it solves, and what it costs

Assessment date: 2026-12-02. This is a product/readiness assessment, not a return forecast.

## Free community project

These libraries are free to use under the MIT license. The goal is a useful,
welcoming public project, not a paid setup service. Prioritize a successful first
run, understandable errors, practical examples and community contributions. Broker
API access, market data and trading charges are separate from the software.

See the [comparison with alternatives](comparisons.md) for the specific reasons
someone might choose this project—or prefer another tool.

## Recommendation

Lead with **tradovate-client as an open-source developer preview**. Its user and
problem are specific: a Python developer wants reusable Tradovate connectivity,
account state and order handling. Invite installation feedback and demo-account
validation. Introduce anybroker as the companion for developers who actually need
multiple broker adapters. Do not market either as a ready-made profitable trading bot.

## Concrete user problems

| User situation | Useful part | What the user still owns |
| --- | --- | --- |
| A Tradovate Python script repeatedly authenticates or mishandles penalties | Token caching/renewal and explicit penalty/captcha handling | Their access entitlement and operating/recovery policy |
| A request times out and the author does not know whether to resend | An explicit uncertain-outcome error and conservative retry behavior | Reconciliation against broker orders/fills; durable intent records |
| A developer needs streaming account or market state | Standalone tradovate-client sockets and subscription handling | Data entitlement, stale-feed detection and application state |
| A developer repeats broker-specific order code | anybroker OrderSpec and capability checks | Contract selection, quantities, unsupported features and venue testing |
| A newcomer wants to inspect the project before paying for API access | Offline preview and synthetic algorithm example | Real broker setup and demo validation later |

## Pros

- Inspectable MIT-licensed source, tests, explicit examples and a repeatable first run.
- No credentials needed to evaluate the order shape and educational state machine.
- Tradovate REST does not require a runtime dependency; socket support is optional.
- Error/recovery behavior is documented, including uncertain outcomes and account scope.
- anybroker lets an application reuse an interface while checking actual venue capabilities.

## Cons and costs

- There is no established profitability, execution-speed advantage, or comparative reliability benchmark.
- Mocked tests cannot establish broker acceptance, real fills, cancellation, or reconnect behavior on the actual service.
- Users need Python skills and must operate their own application; there is no hosted bot service or beginner trading UI.
- API access, market-data licensing and broker restrictions still apply.
- An unattended bot needs strategy validation, durable state, risk limits, restart reconciliation and monitoring beyond these examples.
- anybroker adds another mapping layer and depends on venue SDKs; every adapter expands the maintenance and validation burden.
- anybroker's default duplicate registry is in memory. It is not a durable exactly-once execution service.
- anybroker pins a reviewed tradovate-client release; its adapter does not expose the standalone client's full streaming surface.
- The IBKR adapter uses ib_insync. Its upstream repository is archived, which is a maintenance risk to address before broad IBKR promotion.
- Neither project promises a support response time.

## Alternatives: where they may fit better

| Alternative | Prefer it when | Reason to consider these repos |
| --- | --- | --- |
| Tradovate's official JavaScript examples | You want vendor-authored protocol tutorials or work in JavaScript | A reusable Python package fits your application better |
| Alpaca's official Python SDK | You only need Alpaca and want its native feature surface | You need the same application interface for other supported brokers too |
| CCXT directly | You mainly need crypto exchange functionality | You also need the traditional-broker adapters and accept the extra layer |
| An existing bot platform | You want a ready-to-operate system with its own UI and strategy engine | You want to write and own the application logic yourself |

The last row is a category comparison, not a review of a specific product. We have
not exhaustively benchmarked Reddit projects, wrappers or commercial platforms.
Avoid "better than Reddit", "only library that does this", "never duplicates orders",
"works on every prop firm", "production ready", or claims of better returns.

Primary references checked for this assessment:

- [Tradovate official JavaScript examples](https://github.com/tradovate/example-api-js)
- [Alpaca official Python SDK](https://github.com/alpacahq/alpaca-py)
- [CCXT](https://github.com/ccxt/ccxt)
- [ib_insync archive status](https://github.com/erdewit/ib_insync)
- [Tradovate API](https://api.tradovate.com/)

## What would make a broader launch convincing?

1. A clean install succeeds for a person who did not author the code.
2. That person follows the documented demo workflow without private setup help.
3. A dated, versioned demo-account record covers submission, cancellation, fills,
   account separation and relevant recovery cases.
4. Issues from that run are fixed, tests are added, and the release is tagged.
5. The announcement states exactly which environment and behaviors were validated.

For an early developer preview, recruit a small number of technically capable
reviewers now. For a "ready to run unattended" pitch, the evidence is insufficient.
