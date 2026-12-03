"""Futures contract counts must not be silently rounded down."""

from decimal import Decimal

import pytest

from tradovate_client.errors import ConfigError
from tradovate_client.orders import build_bracket_params, build_modify, build_order


def make_quantity(kind, qty):
    if kind == 'entry':
        return build_order(
            account_id=7,
            account_spec='DEMO',
            action='Buy',
            symbol='SYNTHETIC',
            qty=qty,
            order_type='Market',
            strict=False,
        )['orderQty']
    if kind == 'modify':
        return build_modify(1, qty=qty, order_type='Market')['orderQty']
    if kind == 'current':
        return build_modify(1, current={'orderQty': qty, 'orderType': 'Market'})[
            'orderQty'
        ]
    if kind == 'strategy':
        return build_bracket_params(qty=qty, brackets=[{'qty': 1}])['entryVersion'][
            'orderQty'
        ]
    return build_bracket_params(qty=2, brackets=[{'qty': qty}])['brackets'][0]['qty']


@pytest.mark.parametrize('kind', ['entry', 'modify', 'current', 'strategy', 'leg'])
@pytest.mark.parametrize(
    'qty',
    [
        1.9,
        Decimal('2.0000000000000000001'),
        0,
        -1,
        float('nan'),
        float('inf'),
        True,
        'bad',
    ],
)
def test_invalid_contract_quantities(kind, qty):
    with pytest.raises(ConfigError):
        make_quantity(kind, qty)


@pytest.mark.parametrize('kind', ['entry', 'modify', 'current', 'strategy', 'leg'])
@pytest.mark.parametrize('qty', [2, 2.0, '2', Decimal('2')])
def test_whole_contract_quantities(kind, qty):
    result = make_quantity(kind, qty)
    assert result == 2
    assert type(result) is int
