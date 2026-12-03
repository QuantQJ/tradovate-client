"""Synthetic long/flat strategy demonstration. No network, credentials or real orders.

Signals use the current sample; assumed fills use the NEXT sample. This is a
teaching model, not a backtester: no spread, fees, latency, rejects or liquidity.
"""

import json
import math

from tradovate_client.orders import build_order


def order(side):
    return {
        k: v
        for k, v in build_order(
            account_id=0,
            account_spec='OFFLINE',
            action=side,
            symbol='SYNTHETIC',
            qty=1,
            order_type='Market',
        ).items()
        if v is not None
    }


def simulate(prices):
    prices = list(prices)
    if not prices or any(not math.isfinite(p) or p <= 0 for p in prices):
        raise ValueError('prices must be nonempty, positive and finite')
    position = 0
    pending = None
    events = []
    for index, price in enumerate(prices):
        if pending is not None:
            target, signal_index = pending
            side = 'Buy' if target > position else 'Sell'
            events.append(
                {
                    'signal_index': signal_index,
                    'fill_index': index,
                    'fill_price': price,
                    'side': side,
                    'order': order(side),
                }
            )
            position = target
            pending = None
        # A deliberately simple threshold illustrates state transitions.
        target = 1 if price > 100 else 0
        if target != position:
            pending = (target, index)
    return {
        'mode': 'synthetic-offline',
        'submitted': False,
        'events': events,
        'final_position': position,
        'pending_target': None if pending is None else pending[0],
    }


if __name__ == '__main__':
    print(json.dumps(simulate([99, 101, 102, 99, 98]), indent=2, default=str))
