# Request limits and uncertain writes

These libraries do not provide a global request-budget scheduler. Handling a broker
penalty response is different from budgeting requests across strategies, processes,
accounts and endpoints. Do not treat numbers in forum posts as a universal allowance.
Confirm the current limits for your account and endpoints with your broker.

Tradovate's [official penalty tutorial](https://github.com/tradovate/example-api-js/blob/main/tutorial/Access/EX-3-Time-Penalty/README.md)
describes `p-ticket`, the required `p-time` wait, and `p-captcha`. The standalone
client handles supported penalty responses and bounded HTTP 429 retries; a captcha requires stopping rather than
trying to solve it through this library. See the [API reference](api-reference.md).

Use one long-lived client where practical, renew tokens rather than repeatedly
logging in, prefer subscribed updates over tight polling, and budget all consumers
of the same account together. Avoid unbounded retry loops. Log redacted request counts
and error classes so you can identify the source of throttling. The library does
not promise that a workload will remain below a broker's limits.

A timeout or unclear write response may mean the order was accepted. Do not add a
retry loop around an ambiguous submission. Inspect orders, fills and positions first.
A rate-limit event and an uncertain execution outcome need different handling.
