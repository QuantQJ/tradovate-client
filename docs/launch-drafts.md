# Draft announcements — not posted

Use these after the onboarding changes are merged and linked examples are reachable
on the public default branch. Keep "developer preview" until broker-demo evidence is
recorded. Check each target community's current self-promotion rules before posting;
no particular subreddit placement or moderator approval has been verified here.

## X: tradovate-client

I built a free, MIT-licensed Python client for Tradovate: REST, streaming, token renewal and explicit handling of uncertain order outcomes. Try the offline examples first. Used by me in live and paper trading; release-specific validation limits documented. https://github.com/QuantQJ/tradovate-client

## X: anybroker

Free, MIT-licensed Python tools: anybroker gives Python apps a shared order interface for Tradovate, IBKR, Alpaca and CCXT. Offline examples included. Developer preview, with adapter and restart limits documented. https://github.com/QuantQJ/anybroker

## Reddit: lead with the specific problem

Title: I built a Python Tradovate client and would like feedback on its demo-account workflow

I'm the author of tradovate-client, a free, MIT-licensed Python library for Tradovate's
REST API, account stream and market data. I built it to make the integration work
reusable: token renewal, authentication penalties, request payloads and uncertain
order outcomes.

The repo now has an offline first run and a small synthetic strategy example, so
you can inspect it without credentials. There is also a step-by-step demo-account
workflow for reading an account, explicitly submitting one limit order, and
requesting cancellation. Those example commands do not offer a live switch.

I have used these projects in live and paper trading with brokers and crypto
exchanges. That is my own experience, not a claim that every adapter and order
type is verified.

The limitations matter: automated tests use simulated broker responses; this release's
broker-demo workflow still needs independent validation. The strategy example is a
teaching model, not a profitable strategy or realistic backtest. You still need your
own API access, risk controls and application logic.

I'm looking for Python developers who can try the offline walkthrough and tell me
where setup or the API is confusing. Demo-account feedback would also help, with
credentials and account identifiers removed. If you already use another client,
what would make switching worthwhile—or what should I avoid duplicating?

Repo: https://github.com/QuantQJ/tradovate-client

For people who need several brokers, I also maintain anybroker. It shares an order
interface across supported adapters, but has additional adapter and restart-state
limitations documented here: https://github.com/QuantQJ/anybroker

## Evidence to add later, only after it exists

Replace the demo-validation limitation with the exact release/commit, validation
date, environment, tested operations and report link. Do not imply a demo test
establishes live readiness, profitability, or performance against other libraries.
