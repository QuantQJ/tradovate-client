"""The examples must be usable without credentials and refuse accidental writes."""

import importlib.util
import json
from pathlib import Path

import pytest


def load_example():
    path = Path(__file__).resolve().parents[1] / 'examples/demo.py'
    assert path.exists(), 'runnable onboarding example is missing'
    spec = importlib.util.spec_from_file_location('onboarding_demo', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_offline_preview_never_connects(monkeypatch, capsys):
    demo = load_example()

    def forbidden(*args, **kwargs):
        raise AssertionError('offline preview attempted a connection')

    monkeypatch.setattr(demo, 'connect', forbidden)
    assert demo.main(['preview']) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['mode'] == 'offline'
    assert result['submitted'] is False
    assert result['order']['symbol'] == 'SYNTHETIC'


@pytest.mark.parametrize('price', ['0', '-1', 'nan', 'inf'])
def test_invalid_price_rejected_before_connection(price, monkeypatch):
    demo = load_example()
    monkeypatch.setattr(demo, 'connect', lambda args: pytest.fail('connected'))
    with pytest.raises(SystemExit) as exc:
        demo.main(
            [
                'submit',
                '--account',
                'DEMO',
                '--symbol',
                'TEST',
                '--price',
                price,
                '--request-id',
                'test-1',
                '--confirm-demo',
            ]
        )
    assert exc.value.code == 2


def test_submission_requires_explicit_confirmation(monkeypatch):
    demo = load_example()
    monkeypatch.setattr(demo, 'connect', lambda args: pytest.fail('connected'))
    with pytest.raises(SystemExit) as exc:
        demo.main(
            [
                'submit',
                '--account',
                'DEMO',
                '--symbol',
                'TEST',
                '--price',
                '100',
                '--request-id',
                'test-1',
            ]
        )
    assert exc.value.code == 2


def test_no_live_switch(monkeypatch):
    demo = load_example()
    monkeypatch.setattr(demo, 'connect', lambda args: pytest.fail('connected'))
    with pytest.raises(SystemExit) as exc:
        demo.main(['account', '--account', 'DEMO', '--env', 'live'])
    assert exc.value.code == 2


def load_strategy():
    path = Path(__file__).resolve().parents[1] / 'examples/offline_strategy.py'
    assert path.exists(), 'offline strategy example is missing'
    spec = importlib.util.spec_from_file_location('offline_strategy', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_strategy_fills_on_next_tick_and_does_not_pyramid():
    result = load_strategy().simulate([99, 101, 102, 99, 98])
    assert [
        (e['signal_index'], e['fill_index'], e['fill_price'], e['side'])
        for e in result['events']
    ] == [(1, 2, 102, 'Buy'), (3, 4, 98, 'Sell')]
    assert result['final_position'] == 0
    assert all(e['order'] for e in result['events'])


def test_final_signal_cannot_fill_without_a_later_tick():
    result = load_strategy().simulate([99, 101])
    assert result['events'] == []
    assert result['final_position'] == 0
    assert result['pending_target'] == 1


@pytest.mark.parametrize('prices', [[], [float('nan')], [0], [-1], [float('inf')]])
def test_strategy_rejects_invalid_input(prices):
    with pytest.raises(ValueError):
        load_strategy().simulate(prices)


def test_cancel_cannot_target_another_account(monkeypatch):
    from types import SimpleNamespace

    demo = load_example()

    class Broker:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def account(self):
            return SimpleNamespace(id=7, name='DEMO')

        def get_account(self):
            return SimpleNamespace(id='DEMO', raw={'account': self.account()})

        def positions(self):
            return []

        list_positions = positions

        def working_orders(self):
            other = SimpleNamespace(id=42, account_id=999)
            return [SimpleNamespace(id=42, account_id=999, raw={'order': other})]

        def cancel(self, order_id):
            pytest.fail('cancelled another account order')

    monkeypatch.setattr(demo, 'connect', lambda args: Broker())
    assert (
        demo.main(['cancel', '--account', 'DEMO', '--order-id', '42', '--confirm-demo'])
        == 1
    )


def test_connected_example_selects_demo_only(monkeypatch):
    from types import SimpleNamespace

    demo = load_example()
    calls = []

    def factory(*args, **kwargs):
        calls.append((args, kwargs))
        return object()

    name = 'TradovateClient' if hasattr(demo, 'TradovateClient') else 'open_venue'
    monkeypatch.setattr(demo, name, factory)
    demo.connect(SimpleNamespace(account='DEMO', credential_path='/explicit/key.json'))
    args, kwargs = calls[0]
    assert args[-1].value in ('demo', 'paper')
    assert kwargs['account'] == 'DEMO'
    assert kwargs['credential_path'] == '/explicit/key.json'


def test_ambiguous_write_exits_without_retry(monkeypatch, capsys):
    demo = load_example()
    if hasattr(demo, 'TradovateClient'):
        from tradovate_client import TransportError
    else:
        from anybroker import TransportError
    attempts = []

    def failed(args):
        attempts.append(args)
        raise TransportError('private account details', ambiguous=True)

    monkeypatch.setattr(demo, 'run', failed)
    assert (
        demo.main(
            [
                'submit',
                '--account',
                'DEMO',
                '--symbol',
                'TEST',
                '--price',
                '100',
                '--request-id',
                'test-1',
                '--confirm-demo',
            ]
        )
        == 1
    )
    assert len(attempts) == 1
    output = capsys.readouterr()
    assert 'UNKNOWN' in output.err
    assert 'private account details' not in output.err
    assert output.out == ''


@pytest.mark.parametrize(
    'command,occupied,working,expected',
    [
        ('account', False, False, 0),
        ('submit', True, False, 1),
        ('submit', False, True, 1),
        ('submit', False, False, 0),
        ('cancel', False, True, 0),
    ],
)
def test_demo_operation_lifecycle(
    command, occupied, working, expected, monkeypatch, capsys
):
    from types import SimpleNamespace

    demo = load_example()
    writes = []

    class Broker:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def account(self):
            return SimpleNamespace(id=7, name='DEMO')

        def get_account(self):
            return SimpleNamespace(id='DEMO', raw={'account': self.account()})

        def positions(self):
            return [SimpleNamespace(is_flat=False)] if occupied else []

        list_positions = positions

        def working_orders(self):
            order = SimpleNamespace(id=42, account_id=7)
            return (
                [SimpleNamespace(id=42, account_id=7, raw={'order': order})]
                if working
                else []
            )

        def find_contract(self, symbol):
            return SimpleNamespace(name=symbol)

        def limit(self, side, symbol, qty, price, **kwargs):
            writes.append(
                ('submit', side, symbol, qty, price, kwargs['client_order_id'])
            )
            return {'orderId': 42}

        def place(self, spec):
            writes.append(
                (
                    'submit',
                    spec.side.value.title(),
                    spec.symbol,
                    spec.qty,
                    spec.limit_price,
                    spec.client_order_id,
                )
            )
            return SimpleNamespace(id='42', status='Working')

        def cancel(self, order_id):
            writes.append(('cancel', str(order_id)))

    monkeypatch.setattr(demo, 'connect', lambda args: Broker())
    args = [command, '--account', 'DEMO']
    if command == 'submit':
        args += [
            '--symbol',
            'TEST',
            '--side',
            'Sell',
            '--price',
            '100.25',
            '--request-id',
            'test-1',
            '--confirm-demo',
        ]
    elif command == 'cancel':
        args += ['--order-id', '42', '--confirm-demo']
    assert demo.main(args) == expected
    if command == 'submit' and expected == 0:
        assert writes == [('submit', 'Sell', 'TEST', 1, 100.25, 'test-1')]
    elif command == 'cancel':
        assert writes == [('cancel', '42')]
        assert json.loads(capsys.readouterr().out)['confirmed_cancelled'] is False
    else:
        assert writes == []


@pytest.mark.parametrize(
    'reason',
    [
        'use an empty demo account for this example',
        'order is not working in the selected account',
    ],
)
def test_local_refusal_reason_is_visible(reason, monkeypatch, capsys):
    demo = load_example()

    def refuse(args):
        raise demo.DemoRefusal(reason)

    monkeypatch.setattr(demo, 'run', refuse)
    assert demo.main(['account', '--account', 'DEMO']) == 1
    assert reason in capsys.readouterr().err
