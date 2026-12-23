"""TradingView webhook: parsing, deduplication, outcomes and the HTTP surface."""

import http.client
import json
import os
import socket
import threading

import pytest

from fakes import until
from tradovate_client import webhook
from tradovate_client.errors import (
    ConfigError,
    NotFoundError,
    OrderRejected,
    TransportError,
)
from tradovate_client.models import Contract, Order, Position
from tradovate_client.webhook import (
    AlertError,
    Store,
    WebhookConfig,
    Worker,
    make_server,
    parse_alert,
)

SECRET = 's' * 32


def message(**changes):
    data = {'id': 'a1', 'action': 'buy', 'symbol': 'ABCZ6', 'qty': '1'}
    data.update(changes)
    return {k: v for k, v in data.items() if v is not None}


class FakeClient:
    def __init__(self, reply=None, error=None, net_pos=1):
        self.reply = {'orderId': 77} if reply is None else reply
        self.error = error
        self.net_pos = net_pos
        self.placed = []
        self.liquidated = []

    def find_contract(self, name):
        if name != 'ABCZ6':
            raise NotFoundError('no contract')
        return Contract(id=5, name=name)

    def positions(self):
        return [
            Position.from_api(
                {'id': 1, 'accountId': 1, 'contractId': 5, 'netPos': self.net_pos}
            )
        ]

    def _answer(self):
        if self.error:
            raise self.error
        return self.reply

    def place(self, **kw):
        self.placed.append(kw)
        return self._answer()

    def liquidate(self, contract_id):
        self.liquidated.append(contract_id)
        return self._answer()


def config(tmp_path, **changes):
    options = {
        'secret': SECRET,
        'env': 'demo',
        'account': 'DEMO1',
        'dry_run': False,
        'state_path': str(tmp_path / 'state.db'),
        'host': '127.0.0.1',
        'port': 0,
        'allow_ips': ['127.0.0.1'],
    }
    options.update(changes)
    return WebhookConfig(**options)


def run_one(tmp_path, client, alert=None, **changes):
    settings = config(tmp_path, **changes)
    store = Store(settings.state_path)
    worker = Worker(settings, store, client)
    alert = alert or parse_alert(message())
    assert store.claim(alert)
    state = worker.place(alert)
    row = store.recent(1)[0]
    assert row['state'] == state
    return state, row


# ── parsing ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ('prices', 'kind'),
    [
        ({}, 'Market'),
        ({'price': '10.25'}, 'Limit'),
        ({'stop_price': 9}, 'Stop'),
        ({'price': 10, 'stop_price': 9}, 'StopLimit'),
    ],
)
def test_prices_decide_the_order_type(prices, kind):
    assert parse_alert(message(**prices)).order_type.value == kind


@pytest.mark.parametrize('qty', [1, 1.0, '1', '1.0'])
def test_whole_quantities_are_accepted(qty):
    assert parse_alert(message(qty=qty)).qty == 1


@pytest.mark.parametrize(
    'changes',
    [
        {'id': None},
        {'id': '  '},
        {'id': 7},
        {'id': '{{timenow}}'},
        {'symbol': None},
        {'symbol': '{{ticker}}'},
        {'action': None},
        {'action': 'hold'},
        {'qty': None},
        {'qty': 0},
        {'qty': -1},
        {'qty': 1.5},
        {'qty': True},
        {'qty': 'NaN'},
        {'qty': 'Infinity'},
        {'qty': []},
        {'price': 'x'},
        {'price': 0},
        {'stop_loss': 5},
        {'action': 'close', 'qty': 1},
    ],
)
def test_unclear_alerts_are_refused(changes):
    with pytest.raises(AlertError):
        parse_alert(message(**changes))


@pytest.mark.parametrize(
    'body', ['', 'buy 1 ABCZ6', '[]', '{"qty": 1, "qty": 2}', '[' * 100000]
)
def test_bad_json_is_refused(body):
    with pytest.raises(AlertError):
        parse_alert(body)


def test_refusals_never_quote_a_value():
    for field in ('action', 'qty', 'price', 'id'):
        try:
            parse_alert(message(**{field: SECRET}))
        except AlertError as exc:
            assert SECRET not in str(exc)
    with pytest.raises(AlertError) as caught:
        parse_alert(message(**{SECRET: 1}))
    assert SECRET not in str(caught.value)


# ── settings ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    'changes',
    [
        {'secret': 'short'},
        {'env': 'paper'},
        {'env': None},
        {'account': None},
        {'state_path': None},
        {'dry_run': 'false'},
        {'allow_ips': '127.0.0.1'},
        {'symbols': ['ABCZ6']},
        {'fill_wait': True},
        {'fill_wait': '10'},
        {'fill_wait': -1},
        {'fill_wait': float('nan')},
    ],
)
def test_unsafe_settings_are_refused(tmp_path, changes):
    with pytest.raises(ConfigError):
        config(tmp_path, **changes)


def test_dry_run_is_the_default():
    assert WebhookConfig(secret=SECRET, env='live', account='A').dry_run is True


def test_describe_hides_the_secret(tmp_path):
    assert SECRET not in config(tmp_path).describe()


def write_config(tmp_path, data, mode=0o600):
    path = tmp_path / 'webhook.json'
    path.write_text(json.dumps(data))
    os.chmod(str(path), mode)
    return path


def test_config_file(tmp_path):
    good = {'secret': SECRET, 'env': 'demo', 'account': 'A'}
    assert WebhookConfig.from_file(write_config(tmp_path, good)).account == 'A'
    with pytest.raises(ConfigError):
        WebhookConfig.from_file(write_config(tmp_path, dict(good, typo=1)))
    with pytest.raises(ConfigError):
        WebhookConfig.from_file(tmp_path / 'missing.json')


@pytest.mark.skipif(os.name != 'posix', reason='file modes are POSIX')
def test_files_holding_secrets_or_orders_stay_private(tmp_path):
    good = {'secret': SECRET, 'env': 'demo', 'account': 'A'}
    with pytest.raises(ConfigError, match='chmod 600'):
        WebhookConfig.from_file(write_config(tmp_path, good, 0o644))
    Store(tmp_path / 's.db')
    assert (tmp_path / 's.db').stat().st_mode & 0o077 == 0


# ── outcomes ────────────────────────────────────────────────────────────────


def test_an_order_is_sent_as_stated(tmp_path):
    client = FakeClient()
    alert = parse_alert(message(action='sell', qty=2, price=10.5))
    state, row = run_one(tmp_path, client, alert)
    assert (state, row['order_id']) == ('sent', '77')
    sent = client.placed[0]
    assert (sent['action'], sent['symbol'], sent['qty']) == ('Sell', 'ABCZ6', 2)
    assert (sent['order_type'].value, sent['price']) == ('Limit', 10.5)
    assert sent['client_order_id'] == alert.client_order_id


def test_a_dry_run_never_touches_the_client(tmp_path):
    assert run_one(tmp_path, None, dry_run=True)[0] == 'dry_run'


@pytest.mark.parametrize(
    ('client', 'expected'),
    [
        (FakeClient(error=OrderRejected('no')), 'failed'),
        (FakeClient(error=TransportError('refused')), 'failed'),
        (FakeClient(error=TransportError('timeout', ambiguous=True)), 'unknown'),
        (FakeClient(error=RuntimeError('boom')), 'unknown'),
        (FakeClient(reply={}), 'unknown'),
        (FakeClient(reply=[]), 'unknown'),
    ],
)
def test_failures_say_whether_the_order_may_exist(tmp_path, client, expected):
    assert run_one(tmp_path, client)[0] == expected


def test_symbols_are_mapped_and_never_guessed(tmp_path):
    alert = parse_alert(message(symbol='ABC1!'))
    client = FakeClient()
    assert run_one(tmp_path, client, alert)[0] == 'failed'
    assert client.placed == []
    mapped = run_one(
        tmp_path,
        client,
        parse_alert(message(id='a2', symbol='ABC1!')),
        symbols={'ABC1!': 'ABCZ6'},
    )
    assert mapped[0] == 'sent'
    assert client.placed[0]['symbol'] == 'ABCZ6'


def test_close(tmp_path):
    def close(name):
        return parse_alert({'id': name, 'action': 'close', 'symbol': 'ABCZ6'})

    held = FakeClient(net_pos=-2)
    assert run_one(tmp_path, held, close('c1'))[0] == 'sent'
    assert held.liquidated == [5]
    flat = FakeClient(net_pos=0)
    assert run_one(tmp_path, flat, close('c2'))[0] == 'nothing_to_close'
    assert flat.liquidated == []
    refused = FakeClient(reply={'failureReason': 'TradingLocked'})
    assert run_one(tmp_path, refused, close('c3'))[0] == 'failed'


class SlowFill(FakeClient):
    """Accepts an entry at once and shows its position ``after`` reads later."""

    def __init__(self, after=None, status='Working', **kw):
        super().__init__(net_pos=0, **kw)
        self.after, self.status, self.reads = after, status, 0

    def order(self, order_id):
        return Order(id=order_id, status=self.status)

    def positions(self):
        if self.placed and not self.liquidated:
            self.reads += 1
            if self.after is not None and self.reads > self.after:
                self.net_pos = self.placed[0]['qty']
        return super().positions()

    def liquidate(self, contract_id):
        self.net_pos, self.error = 0, None
        return super().liquidate(contract_id)


def enter_then_close(tmp_path, monkeypatch, client, closes=1, **changes):
    monkeypatch.setattr(webhook, 'FILL_POLL', 0.01)
    settings = config(tmp_path, **changes)
    store = Store(settings.state_path)
    worker = Worker(settings, store, client)
    alerts = [parse_alert(message(id='entry'))] + [
        parse_alert({'id': 'exit%d' % n, 'action': 'close', 'symbol': 'ABCZ6'})
        for n in range(closes)
    ]
    for alert in alerts:
        store.claim(alert)
    return [worker.place(alert) for alert in alerts]


def test_an_exit_waits_for_a_fill_that_has_not_shown(tmp_path, monkeypatch):
    client = SlowFill(after=3)
    assert enter_then_close(tmp_path, monkeypatch, client) == ['sent', 'sent']
    assert client.liquidated == [5]


def test_an_exit_waits_when_the_entry_outcome_is_unknown(tmp_path, monkeypatch):
    client = SlowFill(after=3, error=TransportError('timeout', ambiguous=True))
    assert enter_then_close(tmp_path, monkeypatch, client) == ['unknown', 'sent']
    assert client.liquidated == [5]


@pytest.mark.parametrize(
    ('status', 'expected'),
    [('Working', 'not_closed'), ('Rejected', 'nothing_to_close')],
)
def test_an_exit_stops_waiting_for_a_fill_that_never_shows(
    tmp_path, monkeypatch, status, expected
):
    client = SlowFill(status=status)
    states = enter_then_close(tmp_path, monkeypatch, client, fill_wait=0.05)
    assert states == ['sent', expected]
    assert client.reads > 1
    assert client.liquidated == []


def test_only_the_exit_after_an_entry_waits(tmp_path, monkeypatch):
    client = SlowFill(after=0)
    states = enter_then_close(tmp_path, monkeypatch, client, closes=2)
    assert states == ['sent', 'sent', 'nothing_to_close']


def test_no_order_is_sent_if_the_state_cannot_be_written(tmp_path):
    client = FakeClient()
    settings = config(tmp_path)
    store = Store(settings.state_path)
    worker = Worker(settings, store, client)
    alert = parse_alert(message())
    store.claim(alert)
    store.close()
    with pytest.raises(Exception, match='closed'):
        worker.place(alert)
    assert client.placed == []


def test_an_id_survives_a_restart_and_nothing_is_replayed(tmp_path):
    path = tmp_path / 'state.db'
    store = Store(path)
    for name in ('waiting', 'in-flight', 'done'):
        store.claim(parse_alert(message(id=name)))
    store.mark('in-flight', 'sending')
    store.mark('done', 'sent', order_id=1)
    store.close()

    again = Store(path)
    assert again.recover() == 1
    states = {r['id']: r['state'] for r in again.recent(10)}
    assert states == {'waiting': 'not_sent', 'in-flight': 'unknown', 'done': 'sent'}
    assert not again.claim(parse_alert(message(id='waiting')))


def test_stop_finishes_the_current_order_and_drops_the_queue(tmp_path):
    started, release = threading.Event(), threading.Event()

    class Slow(FakeClient):
        def place(self, **kw):
            started.set()
            release.wait(3)
            return super().place(**kw)

    client = Slow()
    settings = config(tmp_path)
    store = Store(settings.state_path)
    worker = Worker(settings, store, client)
    worker.start()
    worker.accept(parse_alert(message(id='one')))
    worker.accept(parse_alert(message(id='two')))
    assert started.wait(3)
    stopper = threading.Thread(target=worker.stop)
    stopper.start()
    assert until(worker._stop.is_set)
    release.set()
    stopper.join(3)
    assert len(client.placed) == 1
    states = {r['id']: r['state'] for r in store.recent(10)}
    assert states == {'one': 'sent', 'two': 'accepted'}


# ── HTTP ────────────────────────────────────────────────────────────────────


@pytest.fixture
def serve(tmp_path):
    running = []

    def start(client=None, **changes):
        settings = config(tmp_path, **changes)
        store = Store(settings.state_path)
        worker = Worker(settings, store, client or FakeClient())
        server = make_server(settings, worker)
        worker.start()
        thread = threading.Thread(
            target=server.serve_forever, kwargs={'poll_interval': 0.01}
        )
        thread.start()
        running.append((server, thread, worker))
        return server, worker

    yield start
    for server, thread, worker in running:
        server.shutdown()
        server.server_close()
        thread.join(3)
        worker.stop()


def post(server, body, path=webhook.PATH, headers=None):
    connection = http.client.HTTPConnection(*server.server_address[:2], timeout=3)
    if not isinstance(body, str):
        body = json.dumps(body)
    connection.request('POST', path, body, headers or {})
    response = connection.getresponse()
    result = response.status, json.loads(response.read())
    connection.close()
    return result


def test_a_repeated_alert_is_one_order(serve):
    client = FakeClient()
    server, worker = serve(client)
    alert = message(secret=SECRET)
    assert post(server, alert) == (202, {'status': 'accepted'})
    assert post(server, alert) == (200, {'status': 'duplicate'})
    assert until(lambda: worker.store.recent(1)[0]['state'] == 'sent')
    assert len(client.placed) == 1


def test_wrong_secret_path_and_sender_look_the_same(serve):
    client = FakeClient()
    server, _ = serve(client)
    hidden = (404, {'status': 'not found'})
    assert post(server, message()) == hidden
    assert post(server, message(secret='x' * 32)) == hidden
    assert post(server, message(secret=['x'])) == hidden
    assert post(server, message(secret=SECRET), path='/') == hidden
    blocked, _ = serve(client, allow_ips=webhook.TRADINGVIEW_IPS)
    assert post(blocked, message(secret=SECRET)) == hidden
    assert client.placed == []


def test_forwarded_address_counts_only_from_a_trusted_proxy(serve):
    known = webhook.TRADINGVIEW_IPS[0]
    alert = message(secret=SECRET)
    untrusting, _ = serve(allow_ips=[known])
    assert post(untrusting, alert, headers={'X-Forwarded-For': known})[0] == 404
    trusting, _ = serve(allow_ips=[known], trusted_proxies=['127.0.0.1'])
    spoofed = {'X-Forwarded-For': known + ', 203.0.113.9'}
    assert post(trusting, alert, headers=spoofed)[0] == 404
    honest = {'X-Forwarded-For': '203.0.113.9, ' + known}
    assert post(trusting, alert, headers=honest)[0] == 202


def test_a_refused_alert_reaches_neither_the_broker_nor_the_log(serve, capsys):
    client = FakeClient()
    server, worker = serve(client)
    assert post(server, message(secret=SECRET, qty=None))[0] == 400
    assert post(server, 'buy 1 ABCZ6')[0] == 400
    assert client.placed == []
    assert worker.store.recent(5) == []
    assert SECRET not in capsys.readouterr().err


def test_an_unwritable_state_file_refuses_the_alert(serve):
    server, worker = serve()
    worker.store.close()
    assert post(server, message(secret=SECRET))[0] == 503


@pytest.mark.parametrize(
    'headers',
    [
        'Content-Length: 5_0',
        'Content-Length: 1\r\nContent-Length: 2',
        'Transfer-Encoding: chunked',
        'X-None: 1',
        'Content-Length: 999999',
    ],
)
def test_malformed_lengths_are_refused(serve, headers):
    server, _ = serve()
    with socket.create_connection(server.server_address[:2], timeout=3) as raw:
        raw.sendall(
            ('POST %s HTTP/1.1\r\n%s\r\n\r\n' % (webhook.PATH, headers)).encode()
        )
        assert raw.recv(200).split()[1] in (b'400', b'413')


def test_a_stalled_request_is_cut_off(serve, monkeypatch):
    monkeypatch.setattr(webhook, 'READ_TIMEOUT', 0.2)
    server, _ = serve()
    with socket.create_connection(server.server_address[:2], timeout=3) as raw:
        raw.sendall(
            ('POST %s HTTP/1.1\r\nContent-Length: 50\r\n\r\n{' % webhook.PATH).encode()
        )
        assert raw.recv(200) == b''


class Broker(FakeClient):
    """Holds a position, so an exit placed before its entry finds none."""

    def __init__(self):
        super().__init__(net_pos=0)

    def place(self, **kw):
        self.net_pos += kw['qty']
        return super().place(**kw)

    def liquidate(self, contract_id):
        self.net_pos = 0
        return super().liquidate(contract_id)


def entry_and_exit():
    entry = message(id='entry', secret=SECRET)
    leave = {'id': 'exit', 'secret': SECRET, 'action': 'close', 'symbol': 'ABCZ6'}
    return entry, leave


def outcomes(worker):
    def states():
        return {r['id']: r['state'] for r in worker.store.recent(5)}

    assert until(lambda: not {'accepted', 'sending'} & set(states().values()))
    return states()


def test_an_exit_waits_for_an_entry_still_being_recorded(serve):
    broker = Broker()
    server, worker = serve(broker)
    claim, claimed, exit_done = worker.store.claim, threading.Event(), threading.Event()

    def slow_claim(alert):
        fresh = claim(alert)
        if alert.id == 'entry':
            claimed.set()
            exit_done.wait(0.3)
        return fresh

    worker.store.claim = slow_claim
    entry, leave = entry_and_exit()
    first = threading.Thread(target=post, args=(server, entry))
    first.start()
    assert claimed.wait(3)
    assert post(server, leave)[0] == 202
    exit_done.set()
    first.join(3)
    assert outcomes(worker) == {'entry': 'sent', 'exit': 'sent'}
    assert broker.net_pos == 0


def test_an_exit_waits_for_an_entry_still_being_received(serve):
    broker = Broker()
    server, worker = serve(broker)
    entry, leave = entry_and_exit()
    body = json.dumps(entry).encode()
    exit_done = threading.Event()

    def send_exit():
        assert post(server, leave)[0] == 202
        exit_done.set()

    with socket.create_connection(server.server_address[:2], timeout=3) as raw:
        head = 'POST %s HTTP/1.1\r\nContent-Length: %d\r\n\r\n'
        raw.sendall((head % (webhook.PATH, len(body))).encode() + body[:9])
        second = threading.Thread(target=send_exit)
        second.start()
        exit_done.wait(0.3)
        raw.sendall(body[9:])
        assert raw.recv(200).split()[1] == b'202'
    second.join(3)
    assert outcomes(worker) == {'entry': 'sent', 'exit': 'sent'}
    assert broker.net_pos == 0


def test_a_stalled_request_does_not_hold_later_alerts_for_good(serve, monkeypatch):
    monkeypatch.setattr(webhook, 'READ_TIMEOUT', 0.2)
    broker = Broker()
    server, worker = serve(broker)
    with socket.create_connection(server.server_address[:2], timeout=3) as raw:
        raw.sendall(
            ('POST %s HTTP/1.1\r\nContent-Length: 50\r\n\r\n{' % webhook.PATH).encode()
        )
        try:
            post(server, message(secret=SECRET))
        except (OSError, http.client.HTTPException):
            pass  # its own time ran out too; it is recorded all the same
        assert until(lambda: broker.placed)


def test_health_reveals_nothing_else(serve):
    server, _ = serve()
    connection = http.client.HTTPConnection(*server.server_address[:2], timeout=3)
    connection.request('GET', '/healthz')
    assert connection.getresponse().read() == b'{"status": "ok"}'
    connection.request('GET', webhook.PATH)
    assert connection.getresponse().status == 404


# ── command line ────────────────────────────────────────────────────────────


def test_secret_command(capsys):
    assert webhook.main(['secret']) == 0
    assert len(capsys.readouterr().out.strip()) >= webhook.MIN_SECRET_LENGTH


def test_log_command(tmp_path, capsys):
    state = tmp_path / 's.db'
    Store(state).claim(parse_alert(message()))
    path = write_config(
        tmp_path,
        {'secret': SECRET, 'env': 'demo', 'account': 'A', 'state_path': str(state)},
    )
    assert webhook.main(['log', '--config', str(path)]) == 0
    assert json.loads(capsys.readouterr().out)['id'] == 'a1'


def test_check_reads_and_never_orders(tmp_path, monkeypatch):
    class Checked(FakeClient):
        def account(self):
            return type('A', (), {'name': 'DEMO1'})()

    client = Checked()
    monkeypatch.setattr(WebhookConfig, 'client', lambda self: client)
    good = {'secret': SECRET, 'env': 'demo', 'account': 'A'}
    path = write_config(tmp_path, dict(good, symbols={'ABC1!': 'ABCZ6'}))
    assert webhook.main(['check', '--config', str(path)]) == 0
    path = write_config(tmp_path, dict(good, symbols={'ABC1!': 'NOPE'}))
    assert webhook.main(['check', '--config', str(path)]) == 1
    assert client.placed == []
