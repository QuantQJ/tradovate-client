# Launch drafts — nothing posted

Current releases: **tradovate-client 0.2.2** and **anybroker 0.2.1**.
These drafts are for the maintainer to review and rewrite in his own voice. No social
posts, replies, newsletter submissions or directory PRs have been sent. Check the
actual community rules on posting day; free/open-source status is not an exemption.
Never conceal authorship. In a community that prohibits promotion, omit the product
mention rather than disguising it as an unaffiliated recommendation.

## X — four short posts

1. Your broker request timed out. Did the order go through? I built free Python tools for handling that uncertainty: tradovate-client 0.2.2 and anybroker 0.2.1. MIT, developer previews. https://github.com/QuantQJ/anybroker

2. An unclear submission stays unresolved. With anybroker's opt-in SQLite tracking, the same retained intent stays blocked after restart until reconciliation. One executor per account, local disk. No exactly-once guarantee.

3. Try the offline preview without credentials. Then use the Tradovate demo or Alpaca paper walkthrough. The libraries handle broker communication; you supply the strategy and risk controls. https://github.com/QuantQJ/tradovate-client

4. Release checks: 414 and 506 tests using simulated broker responses, plus clean installs and offline examples. No new broker trades in those checks. I'd value first-run feedback. https://github.com/QuantQJ/anybroker/blob/main/docs/validation.md

## Reddit — technical discussion draft

Title: How I handle an uncertain broker submission in a Python client

I wrote two free MIT Python libraries, tradovate-client and anybroker. The problem
I want feedback on is what an application should do when an order request times out.

A timeout doesn't prove rejection. My implementation keeps the intent unresolved,
blocks a repeat, and requires checking broker orders and fills. anybroker 0.2.1 can
commit that intent to local SQLite before sending, so the record survives a restart.
This is opt-in, and all submissions must use the same retained file and intent IDs.
It is not a distributed exactly-once system.

The patch also commits IBKR's qualified instrument symbol before sending and avoids
downgrading unrelated orders when another executor already claimed an intent. I
added regressions around the failures rather than relying only on happy-path tests.

You can try the offline examples without an account. Connected examples cover
Tradovate demo and Alpaca paper. Tests simulate broker responses; no release-specific
real-service validation is published yet. I have earlier live/paper experience with
these projects, but that is separate evidence.

How do you preserve and reconcile uncertain intent in your own integrations?
Where does this approach stop being useful for your setup?

Source and limits: https://github.com/QuantQJ/anybroker

Posting placement is unverified. Use only where the current rules permit this
technical discussion and authorship disclosure; do not assume r/algotrading allows it.

## r/Python showcase draft

What My Project Does: tradovate-client 0.2.2 handles Tradovate REST, token renewal,
penalties and sockets. anybroker 0.2.1 provides an order interface across Tradovate,
IBKR, Alpaca and CCXT, with opt-in persistent submission tracking for native adapters.

Target Audience: Python developers implementing their own trading applications.
These are free MIT developer previews. Offline examples need no account. Broker
API/data charges and account eligibility remain separate.

Comparison: direct official SDKs can be simpler for one broker; CCXT is the direct
crypto option. These libraries focus on reusable broker communication and explicit
uncertain-order handling. No latency, profitability or superiority benchmark is claimed.
The IBKR adapter still depends on archived ib_insync; evaluate its maintenance limits.

I wrote these and would welcome reports of confusing setup steps. Automated release
tests use simulated responses; real-service release validation remains pending.
https://github.com/QuantQJ/tradovate-client
https://github.com/QuantQJ/anybroker

Use the currently allowed showcase venue; recheck the live subreddit rules first.

## Show HN draft

Title: Show HN: Python broker clients with explicit uncertain-order handling

I built two free MIT libraries for Python trading applications. tradovate-client
handles Tradovate's REST API and sockets. anybroker shares an order interface across
supported venues and can persist order intent before sending.

The interesting case is a timeout after the broker may have accepted an order.
The library reports uncertainty rather than blindly replaying it. With persistence
enabled, a retained intent remains blocked after restart until reconciliation.
Local disk and one executor per account are the supported model.

Try it without credentials:

```sh
git clone --branch v0.2.2 https://github.com/QuantQJ/tradovate-client.git
cd tradovate-client
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python examples/demo.py preview
```

It prints an invented order and sends nothing. This is a developer preview, not a
strategy. Release checks include 414 and 506 simulated-response tests, builds and
fresh installs. They placed no new paper/live orders. I'd particularly like feedback
on the first run and the recovery API.

https://github.com/QuantQJ/anybroker

Submit the runnable project, not a release-note announcement. Read the current
[Show HN guidelines](https://news.ycombinator.com/showhn.html); do not solicit votes.

## LinkedIn draft

I released two free MIT Python libraries: tradovate-client 0.2.2 and anybroker 0.2.1.

They address a practical integration problem: after a timeout, your application
may not know whether the broker accepted an order. The libraries report uncertain
outcomes explicitly; anybroker offers opt-in SQLite tracking across restarts and
an explicit reconciliation step.

Tradovate-client covers Tradovate REST and streaming. Anybroker provides a shared
order interface for Tradovate, IBKR, Alpaca and CCXT. They are developer previews,
with offline examples and Tradovate demo/Alpaca paper walkthroughs. Broker costs
and account requirements still apply.

The release checks used simulated responses and placed no new trades. They do not
establish live reliability or improved returns. If you build Python trading tools,
I'd value feedback on the first-run instructions.

https://github.com/QuantQJ/tradovate-client
https://github.com/QuantQJ/anybroker

## Reply principles

Answer the person's actual question before mentioning a project. Disclose authorship
if mentioning yours. Link the official broker requirements for eligibility questions;
do not repeat a guessed subscription price. For uncertain orders, explain why absence
from one query is not proof of rejection. For a single venue, discuss its direct SDK
before suggesting an abstraction. Do not send unsolicited DMs or copy the same reply
across communities.
