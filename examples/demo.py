"""Run an offline preview or an explicit Tradovate demo-account operation.

No live environment option. A submitted limit order may fill immediately.
Stopping this process does not cancel orders or close positions.
"""

import argparse
import json
import math
import sys

from tradovate_client import (
    Action,
    ConfigError,
    Env,
    OrderType,
    TradovateClient,
    TradovateError,
)
from tradovate_client.orders import build_order


class DemoRefusal(ConfigError):
    """A safe, locally authored onboarding refusal."""


def positive_price(value):
    price = float(value)
    if not math.isfinite(price) or price <= 0:
        raise argparse.ArgumentTypeError('price must be finite and greater than zero')
    return price


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command', required=True)
    commands.add_parser('preview', help='offline sample; no credentials or connection')
    for name in ('account', 'submit', 'cancel'):
        cmd = commands.add_parser(name)
        cmd.add_argument(
            '--account', required=True, help='exact demo account name or ID'
        )
        cmd.add_argument('--credential-path', help='or set TRADOVATE_CREDENTIALS')
        if name in ('submit', 'cancel'):
            cmd.add_argument('--confirm-demo', required=True, action='store_true')
        if name == 'submit':
            cmd.add_argument(
                '--symbol', required=True, help='exact unexpired contract name'
            )
            cmd.add_argument('--side', choices=('Buy', 'Sell'), default='Buy')
            cmd.add_argument('--price', required=True, type=positive_price)
            cmd.add_argument(
                '--request-id', required=True, help='unique ID; do not blindly resend'
            )
        if name == 'cancel':
            cmd.add_argument('--order-id', required=True, type=int)
    return cli


def connect(args):
    return TradovateClient(
        Env.DEMO, account=args.account, credential_path=args.credential_path
    )


def preview():
    return {
        key: value
        for key, value in build_order(
            account_id=0,
            account_spec='OFFLINE',
            action=Action.BUY,
            symbol='SYNTHETIC',
            qty=1,
            order_type=OrderType.LIMIT,
            price=100.0,
        ).items()
        if value is not None
    }


def run(args):
    client = connect(args)
    account = client.account()
    positions = client.positions()
    orders = [o for o in client.working_orders() if o.account_id == account.id]
    if args.command == 'account':
        return {
            'account': account.name,
            'positions': len([p for p in positions if not p.is_flat]),
            'working_orders': len(orders),
        }
    if args.command == 'cancel':
        if args.order_id not in {order.id for order in orders}:
            raise DemoRefusal('order is not working in the selected account')
        client.cancel(args.order_id)
        return {
            'cancel_requested': args.order_id,
            'confirmed_cancelled': False,
            'next_step': 'inspect broker orders and positions; a cancel may race a fill',
        }
    if any(not p.is_flat for p in positions) or orders:
        raise DemoRefusal('use an empty demo account for this example')
    contract = client.find_contract(args.symbol)
    reply = client.limit(
        args.side,
        contract.name,
        1,
        args.price,
        client_order_id=args.request_id,
        is_automated=True,
    )
    return {
        'submitted': True,
        'reply': reply,
        'next_step': 'inspect the broker; use cancel only if still working',
    }


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == 'preview':
        print(
            json.dumps(
                {'mode': 'offline', 'submitted': False, 'order': preview()}, default=str
            )
        )
        return 0
    print('Environment: Tradovate DEMO; account: ' + args.account, file=sys.stderr)
    print('Exit does not cancel orders or close positions.', file=sys.stderr)
    try:
        result = run(args)
    except DemoRefusal as exc:
        print('Operation refused: ' + str(exc), file=sys.stderr)
        return 1
    except TradovateError as exc:
        # Broker error bodies can contain account information. Do not dump them.
        print('Operation failed: ' + type(exc).__name__, file=sys.stderr)
        if getattr(exc, 'ambiguous', False):
            print(
                'Outcome UNKNOWN. Inspect the broker account before any resend.',
                file=sys.stderr,
            )
        else:
            print(
                'Check account access, credentials, contract and broker state. See docs/getting-started.md.',
                file=sys.stderr,
            )
        return 1
    print(json.dumps(result, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
