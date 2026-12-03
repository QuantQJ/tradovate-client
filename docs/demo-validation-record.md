# Release-specific broker validation worksheet

Status: **NOT RUN**. This is a worksheet, not evidence of completed trading.
Use a demo/paper account explicitly selected by its owner. Record no credentials or
account identifiers. Do not turn an uncertain outcome into a resend.

| Field | Value |
| --- | --- |
| Release/tag | tradovate-client 0.2.2 / anybroker 0.2.1 |
| Date and timezone | Pending |
| Python / OS / SDK versions | Pending |
| Broker and environment | Pending |
| Redacted account alias | Pending |
| Authorized instrument, side, quantity and limit price | Pending |
| Persistent registry path retained across restart | Pending |

| Check | Status | Redacted observation |
| --- | --- | --- |
| Account read matches selected demo/paper account | NOT RUN | |
| Starting positions and working orders inspected | NOT RUN | |
| One authorized limit order observed at broker | NOT RUN | |
| Cancel requested if still working; final status read | NOT RUN | |
| Any fill recorded and resulting position inspected | NOT RUN | |
| Separate controlled socket disconnect/reconnect | NOT RUN | |
| Broker state compared after reconnect | NOT RUN | |
| Restart with same persistence file and intent ID | NOT RUN | |
| Retained intent blocked until explicit reconciliation | NOT RUN | |
| Reconciled order reused without another send | NOT RUN | |
| Final positions/orders checked; any cleanup separately authorized | NOT RUN | |

Keep ordinary order-lifecycle and disconnect experiments separate. Do not disconnect
while relying on local-only protection. For a disconnect test first establish the
broker-side order state and an independent way to inspect the account. Record a
fill/cancel race as observed; a cancellation acknowledgment is not a final outcome.
