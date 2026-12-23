"""TradingView alerts to Tradovate orders.

    tradovate-webhook secret
    tradovate-webhook check --config webhook.json
    tradovate-webhook serve --config webhook.json

TradingView POSTs the alert message, sends no custom headers, and gives up
after three seconds. So the shared secret travels in the JSON body, and the
reply is a receipt: 202 means the alert was recorded and queued, never that an
order was filled. The state file holds the outcome.

Nothing is inferred. An alert with no size, no id, a field this module does
not know, or a symbol Tradovate does not know is refused.

Each alert carries an ``id``, written to the state file before any order is
sent. The same id is never sent twice, including after a restart. An order
whose outcome is unknown is recorded as ``unknown`` and never replayed.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import pathlib
import queue
import secrets
import signal
import socket
import sqlite3
import sys
import threading
import time
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, NamedTuple

from .client import TradovateClient
from .enums import Action, Env, OrderType
from .errors import ConfigError, TradovateError, raise_for_result
from .stream import TERMINAL_STATUSES

__all__ = [
    'Alert',
    'AlertError',
    'Store',
    'TRADINGVIEW_IPS',
    'WebhookConfig',
    'Worker',
    'make_server',
    'parse_alert',
]

#: TradingView's documented webhook senders.
TRADINGVIEW_IPS = (
    '52.89.214.238',
    '34.212.75.30',
    '54.218.53.128',
    '52.32.178.7',
)

PATH = '/tradingview'
MIN_SECRET_LENGTH = 24
MAX_BODY = 64 * 1024
READ_TIMEOUT = 10.0
MAX_IN_FLIGHT = 32
FILL_POLL = 0.5

FIELDS = frozenset({'secret', 'id', 'action', 'symbol', 'qty', 'price', 'stop_price'})
CLOSE_WORDS = frozenset({'close', 'flatten'})


class AlertError(ValueError):
    """The alert was refused. No order was sent.

    Messages name fields, never values, so a secret put in the wrong field
    cannot be echoed back or logged.
    """


class Alert:
    """One validated alert. ``action`` is ``Buy``, ``Sell`` or ``Close``."""

    def __init__(self, *, id, action, symbol, qty=None, price=None, stop_price=None):
        self.id = id
        self.action = action
        self.symbol = symbol
        self.qty = qty
        self.price = price
        self.stop_price = stop_price

    @property
    def is_close(self) -> bool:
        return self.action == 'Close'

    @property
    def order_type(self) -> OrderType:
        if self.price is not None and self.stop_price is not None:
            return OrderType.STOP_LIMIT
        if self.stop_price is not None:
            return OrderType.STOP
        if self.price is not None:
            return OrderType.LIMIT
        return OrderType.MARKET

    @property
    def client_order_id(self) -> str:
        return 'tv-' + hashlib.sha256(self.id.encode()).hexdigest()[:24]


def _no_duplicates(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise AlertError('the alert repeats a field')
    return out


def _load(body):
    try:
        data = json.loads(body, object_pairs_hook=_no_duplicates)
    except AlertError:
        raise
    except (ValueError, RecursionError) as exc:
        raise AlertError('the alert message must be valid JSON') from exc
    if not isinstance(data, dict):
        raise AlertError('the alert message must be a JSON object')
    return data


def _text(data, field) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise AlertError('%s is required and must be text' % field)
    return value.strip()


def _positive(data, field):
    value = data.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise AlertError('%s must be a number' % field)
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation as exc:
        raise AlertError('%s must be a number' % field) from exc
    if not number.is_finite() or number <= 0:
        raise AlertError('%s must be greater than zero' % field)
    return number


def parse_alert(data) -> Alert:
    """Validate an alert, given as JSON text or an already decoded mapping."""
    if isinstance(data, (str, bytes)):
        data = _load(data)
    unknown = set(data) - FIELDS
    if unknown:
        # Ignoring one could drop a field the sender relied on, such as a stop.
        raise AlertError(
            'the alert has %d unsupported field(s); allowed: %s'
            % (len(unknown), ', '.join(sorted(FIELDS)))
        )
    alert_id = _text(data, 'id')
    symbol = _text(data, 'symbol')
    if '{{' in alert_id or '{{' in symbol:
        raise AlertError('TradingView did not fill in a {{placeholder}}')
    word = _text(data, 'action').lower()
    if word in CLOSE_WORDS:
        if any(data.get(f) is not None for f in ('qty', 'price', 'stop_price')):
            raise AlertError(
                'close exits the whole position; drop qty, price and stop_price'
            )
        return Alert(id=alert_id, action='Close', symbol=symbol)
    if word not in ('buy', 'sell'):
        raise AlertError('action must be buy, sell or close')
    qty = _positive(data, 'qty')
    if qty is None:
        raise AlertError('qty is required; no size is assumed')
    if qty != qty.to_integral_value():
        raise AlertError('qty must be a whole number of contracts')
    price = _positive(data, 'price')
    stop_price = _positive(data, 'stop_price')
    return Alert(
        id=alert_id,
        action=(Action.BUY if word == 'buy' else Action.SELL).value,
        symbol=symbol,
        qty=int(qty),
        price=None if price is None else float(price),
        stop_price=None if stop_price is None else float(stop_price),
    )


class WebhookConfig:
    """Settings. ``env`` and ``account`` are required; ``dry_run`` is on."""

    def __init__(
        self,
        *,
        secret,
        env,
        account,
        credential_path=None,
        state_path=None,
        dry_run=True,
        fill_wait=10,
        symbols=None,
        host='127.0.0.1',
        port=8080,
        allow_ips=TRADINGVIEW_IPS,
        trusted_proxies=(),
    ) -> None:
        if not isinstance(secret, str) or len(secret) < MIN_SECRET_LENGTH:
            raise ConfigError(
                'secret must be at least %d characters; run '
                '"tradovate-webhook secret"' % MIN_SECRET_LENGTH
            )
        try:
            self.env = Env(env)
        except ValueError as exc:
            raise ConfigError('env must be "demo" or "live"') from exc
        if not account:
            raise ConfigError('account is required: the exact account name or id')
        if not isinstance(dry_run, bool):
            raise ConfigError('dry_run must be true or false')
        if (
            isinstance(fill_wait, bool)
            or not isinstance(fill_wait, (int, float))
            or not 0 <= fill_wait <= 60
        ):
            raise ConfigError('fill_wait must be a number of seconds from 0 to 60')
        if not dry_run and not state_path:
            raise ConfigError(
                'state_path is required to send orders; it is what stops a '
                'repeated alert becoming a second order after a restart'
            )
        for name, value in (
            ('allow_ips', allow_ips),
            ('trusted_proxies', trusted_proxies),
        ):
            if isinstance(value, str):
                raise ConfigError('%s must be a list' % name)
        if symbols is not None and not isinstance(symbols, dict):
            raise ConfigError('symbols must map a TradingView name to a contract')
        self.secret = secret
        self.account = str(account)
        self.credential_path = credential_path
        self.state_path = state_path
        self.dry_run = dry_run
        self.fill_wait = fill_wait
        self.symbols = dict(symbols or {})
        self.host = host
        self.port = int(port)
        self.allow_ips = frozenset(allow_ips)
        self.trusted_proxies = frozenset(trusted_proxies)

    @classmethod
    def from_file(cls, path) -> WebhookConfig:
        path = pathlib.Path(path).expanduser()
        try:
            if os.name == 'posix' and path.stat().st_mode & 0o077:
                raise ConfigError(
                    '%s holds the secret and is readable by others; '
                    'run: chmod 600 %s' % (path, path)
                )
            data = json.loads(path.read_text(encoding='utf-8'))
        except OSError as exc:
            raise ConfigError('cannot read %s' % path) from exc
        except ValueError as exc:
            raise ConfigError('%s is not valid JSON' % path) from exc
        if not isinstance(data, dict):
            raise ConfigError('%s must hold a JSON object' % path)
        try:
            return cls(**data)
        except TypeError as exc:
            raise ConfigError('%s: %s' % (path, exc)) from exc

    def client(self) -> TradovateClient:
        return TradovateClient(
            self.env, account=self.account, credential_path=self.credential_path
        )

    def describe(self) -> str:
        """A startup summary. Never includes the secret."""
        return 'Tradovate %s, account %s, %s\nlistening on http://%s:%d%s' % (
            self.env.value.upper(),
            self.account,
            'DRY RUN: no orders are sent' if self.dry_run else 'SENDING ORDERS',
            self.host,
            self.port,
            PATH,
        )


class Store:
    """Every accepted alert and its outcome, in SQLite.

    ``accepted`` -> ``sending`` -> ``sent``, ``failed`` or ``unknown``.
    ``dry_run``, ``nothing_to_close``, ``not_closed`` and ``not_sent`` are also
    final. Use one process per file.
    """

    def __init__(self, path=None) -> None:
        if path:
            path = pathlib.Path(path).expanduser()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch(mode=0o600)
            if os.name == 'posix':
                path.chmod(0o600)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(
            str(path) if path else ':memory:', check_same_thread=False
        )
        with self._db:
            self._db.execute(
                'CREATE TABLE IF NOT EXISTS alerts (id TEXT PRIMARY KEY, '
                'at REAL NOT NULL, state TEXT NOT NULL, action TEXT, symbol TEXT, '
                'qty INTEGER, price REAL, stop_price REAL, order_id TEXT, '
                'detail TEXT)'
            )

    def claim(self, alert) -> bool:
        """Record a new alert. False if its id was already recorded."""
        try:
            with self._lock, self._db:
                self._db.execute(
                    'INSERT INTO alerts (id, at, state, action, symbol, qty, '
                    "price, stop_price) VALUES (?, ?, 'accepted', ?, ?, ?, ?, ?)",
                    (
                        alert.id,
                        time.time(),
                        alert.action,
                        alert.symbol,
                        alert.qty,
                        alert.price,
                        alert.stop_price,
                    ),
                )
        except sqlite3.IntegrityError:
            return False
        return True

    def mark(self, alert_id, state, *, order_id=None, detail=None) -> None:
        with self._lock, self._db:
            self._db.execute(
                'UPDATE alerts SET state = ?, order_id = ?, detail = ? WHERE id = ?',
                (
                    state,
                    None if order_id is None else str(order_id),
                    None if detail is None else str(detail)[:1000],
                    alert_id,
                ),
            )

    def recover(self) -> int:
        """Settle alerts a previous run left behind. None are sent.

        Returns how many may have reached the broker.
        """
        with self._lock, self._db:
            self._db.execute(
                "UPDATE alerts SET state = 'not_sent', detail = 'stopped before "
                "sending' WHERE state = 'accepted'"
            )
            return self._db.execute(
                "UPDATE alerts SET state = 'unknown', detail = 'stopped while "
                "sending; check the broker' WHERE state = 'sending'"
            ).rowcount

    def recent(self, limit) -> list[dict]:
        with self._lock:
            cursor = self._db.execute(
                'SELECT * FROM alerts ORDER BY at DESC LIMIT ?', (int(limit),)
            )
            names = [c[0] for c in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]  # noqa: B905

    def close(self) -> None:
        with self._lock:
            self._db.close()


class _Entry(NamedTuple):
    """An order that may not show in the position until ``until``."""

    contract_id: int
    order_id: Any
    until: float


class Worker:
    """Places accepted alerts one at a time, in the order they arrived."""

    def __init__(self, config, store, client=None) -> None:
        self.config = config
        self.store = store
        self.client: Any = client
        self._entries: list[_Entry] = []
        self._queue: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        """Finish the order being sent. Alerts still queued are not sent."""
        self._stop.set()
        self._queue.put(None)
        self._thread.join()

    def accept(self, alert) -> bool:
        if not self.store.claim(alert):
            return False
        self._queue.put(alert)
        return True

    def _run(self) -> None:
        while True:
            alert = self._queue.get()
            if alert is None or self._stop.is_set():
                return
            try:
                state = self.place(alert)
            except Exception as exc:  # the state file failed; keep listening
                state = 'state file error (%s)' % type(exc).__name__
            _log('%s %s: %s' % (alert.action, alert.symbol, state))

    def _entered(self, contract, order_id=None) -> None:
        now = time.monotonic()
        self._entries = [e for e in self._entries if e.until > now]
        until = now + self.config.fill_wait
        self._entries.append(_Entry(contract.id, order_id, until))

    def _is_done(self, entry) -> bool:
        if entry.order_id is None:
            return False
        try:
            return self.client.order(entry.order_id).status in TERMINAL_STATUSES
        except TradovateError:
            return False

    def _position(self, contract) -> str:
        """``held``, ``flat``, or ``unfilled``: flat, with an entry still open.

        An accepted order is not a fill. When one was sent less than
        ``fill_wait`` ago, wait for it to show before calling the account flat.
        """
        now = time.monotonic()
        entries = [
            e for e in self._entries if e.contract_id == contract.id and e.until > now
        ]
        until = max((e.until for e in entries), default=now)
        while True:
            for position in self.client.positions():
                if position.contract_id == contract.id and not position.is_flat:
                    return 'held'
            if time.monotonic() >= until:
                return 'flat' if all(map(self._is_done, entries)) else 'unfilled'
            time.sleep(FILL_POLL)

    def place(self, alert) -> str:
        """Act on one claimed alert and record the outcome."""
        if self.config.dry_run:
            self.store.mark(alert.id, 'dry_run')
            return 'dry_run'
        sending = False
        try:
            name = self.config.symbols.get(alert.symbol, alert.symbol)
            contract = self.client.find_contract(name)
            if contract.name != name:
                raise ConfigError('Tradovate matched a different contract')
            if alert.is_close:
                position = self._position(contract)
                if position == 'unfilled':
                    self.store.mark(
                        alert.id,
                        'not_closed',
                        detail='an order sent just before has not filled; '
                        'it may still fill, so check the account',
                    )
                    return 'not_closed'
                if position == 'flat':
                    self.store.mark(alert.id, 'nothing_to_close')
                    return 'nothing_to_close'
            # Written first: a crash from here on must read as "may have gone".
            self.store.mark(alert.id, 'sending')
            sending = True
            if alert.is_close:
                reply = raise_for_result(self.client.liquidate(contract.id))
            else:
                reply = self.client.place(
                    action=alert.action,
                    symbol=contract.name,
                    qty=alert.qty,
                    order_type=alert.order_type,
                    price=alert.price,
                    stop_price=alert.stop_price,
                    client_order_id=alert.client_order_id,
                )
        except TradovateError as exc:
            unknown = sending and getattr(exc, 'ambiguous', False)
            if unknown and not alert.is_close:
                self._entered(contract)
            state = 'unknown' if unknown else 'failed'
            self.store.mark(alert.id, state, detail=exc)
            return state
        except Exception as exc:
            if sending and not alert.is_close:
                self._entered(contract)
            state = 'unknown' if sending else 'failed'
            self.store.mark(alert.id, state, detail=type(exc).__name__)
            return state
        order_id = reply.get('orderId') if isinstance(reply, dict) else None
        if alert.is_close:
            self._entries = [e for e in self._entries if e.contract_id != contract.id]
        else:
            self._entered(contract, order_id)
        if order_id is None:
            self.store.mark(alert.id, 'unknown', detail='the reply had no order id')
            return 'unknown'
        self.store.mark(alert.id, 'sent', order_id=order_id)
        return 'sent'


class _Line:
    """Open connections in arrival order, each until its alert is queued.

    Requests are read on separate threads, so a later alert can be ready
    first. It waits here, or an exit could run before its entry. A connection
    is dropped after ``READ_TIMEOUT``, which bounds the wait.
    """

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._open: list[socket.socket] = []

    def join(self, connection) -> None:
        with self._changed:
            self._open.append(connection)

    def wait_turn(self, connection) -> None:
        with self._changed:
            self._changed.wait_for(lambda: self._open[0] is connection)

    def leave(self, connection) -> None:
        with self._changed:
            if connection in self._open:
                self._open.remove(connection)
                self._changed.notify_all()


def _log(message) -> None:
    print(message, file=sys.stderr, flush=True)


def make_server(config, worker) -> ThreadingHTTPServer:
    """The HTTP server. Put it behind HTTPS; it speaks plain HTTP."""
    line = _Line()

    class Handler(BaseHTTPRequestHandler):
        # HTTP/1.0, the base class default, closes after every reply, so bytes
        # left unread by a refusal cannot be parsed as another request.
        timeout = READ_TIMEOUT
        server_version = 'tradovate-webhook'
        sys_version = ''

        def handle(self) -> None:
            # The socket timeout is per read. This bounds the whole request.
            cutoff = threading.Timer(READ_TIMEOUT, self._cut_off)
            cutoff.daemon = True
            cutoff.start()
            try:
                super().handle()
            finally:
                cutoff.cancel()

        def _cut_off(self) -> None:
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        def log_message(self, format, *args) -> None:
            pass

        def _reply(self, code, **payload) -> None:
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _sender(self) -> str:
            peer = self.client_address[0]
            if peer not in config.trusted_proxies:
                return peer
            # The last entry is the one the trusted proxy added itself.
            lines = self.headers.get_all('X-Forwarded-For') or []
            hops = [h.strip() for h in ','.join(lines).split(',') if h.strip()]
            return hops[-1] if hops else peer

        def do_GET(self) -> None:
            if self.path == '/healthz':
                self._reply(200, status='ok')
            else:
                self._reply(404, status='not found')

        def do_POST(self) -> None:
            # Wrong path, sender and secret all answer 404, so a scanner
            # learns nothing from the difference.
            sender = self._sender()
            if self.path != PATH or sender not in config.allow_ips:
                _log('refused: wrong path or sender %s' % sender)
                self._reply(404, status='not found')
                return
            lengths = self.headers.get_all('Content-Length') or []
            if (
                self.headers.get('Transfer-Encoding')
                or len(lengths) != 1
                or not (lengths[0].isascii() and lengths[0].isdigit())
                or len(lengths[0]) > 10
            ):
                self._reply(400, status='refused', detail='bad Content-Length')
                return
            length = int(lengths[0])
            if length > MAX_BODY:
                self._reply(413, status='refused', detail='alert too large')
                return
            body = self.rfile.read(length)
            if len(body) != length:
                return
            try:
                data = _load(body)
            except AlertError as exc:
                _log('refused: %s' % exc)
                self._reply(400, status='refused', detail=str(exc))
                return
            given = data.get('secret')
            if not isinstance(given, str) or not hmac.compare_digest(
                given.encode('utf-8', 'replace'),
                config.secret.encode('utf-8', 'replace'),
            ):
                _log('refused: wrong secret')
                self._reply(404, status='not found')
                return
            try:
                alert = parse_alert(data)
                line.wait_turn(self.connection)
                fresh = worker.accept(alert)
                line.leave(self.connection)
            except AlertError as exc:
                _log('refused: %s' % exc)
                self._reply(400, status='refused', detail=str(exc))
                return
            except sqlite3.Error:
                _log('refused: could not write the state file')
                self._reply(503, status='refused', detail='not recorded, not sent')
                return
            if fresh:
                self._reply(202, status='accepted')
            else:
                _log('repeat ignored: %s %s' % (alert.action, alert.symbol))
                self._reply(200, status='duplicate')

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        slots = threading.BoundedSemaphore(MAX_IN_FLIGHT)

        def process_request(self, request, client_address) -> None:
            if not self.slots.acquire(blocking=False):
                self.shutdown_request(request)
                return
            # Other senders are refused, so they never hold up an alert.
            if client_address[0] in config.allow_ips | config.trusted_proxies:
                line.join(request)
            try:
                super().process_request(request, client_address)
            except BaseException:
                line.leave(request)
                self.slots.release()
                raise

        def process_request_thread(self, request, client_address) -> None:
            try:
                super().process_request_thread(request, client_address)
            finally:
                line.leave(request)
                self.slots.release()

        def handle_error(self, request, client_address) -> None:
            if not isinstance(sys.exc_info()[1], OSError):
                super().handle_error(request, client_address)

    return Server((config.host, config.port), Handler)


def _check(config) -> TradovateClient:
    """Sign in and read back the account and every mapped contract."""
    client = config.client()
    account = client.account()
    _log('signed in: %s account %s' % (config.env.value, account.name))
    for source, name in config.symbols.items():
        if client.find_contract(name).name != name:
            raise ConfigError('Tradovate has no contract named %s' % name)
        _log('%s -> %s' % (source, name))
    return client


def _on_terminate(*_args) -> None:
    """Stop on SIGTERM the way Ctrl-C does, finishing the order being sent."""
    raise KeyboardInterrupt


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(
        prog='tradovate-webhook', description='TradingView alerts to Tradovate.'
    )
    commands = cli.add_subparsers(dest='command', required=True)
    commands.add_parser('secret', help='print a new shared secret')
    for name, text in (
        ('check', 'sign in and verify the setup; sends no order'),
        ('serve', 'listen for alerts'),
        ('log', 'print recorded alerts and outcomes'),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument('--config', required=True)
        if name == 'log':
            command.add_argument('--limit', type=int, default=50)
    args = cli.parse_args(argv)
    if args.command == 'secret':
        print(secrets.token_urlsafe(32))
        return 0
    try:
        config = WebhookConfig.from_file(args.config)
        if args.command == 'check':
            _check(config)
            return 0
        if args.command == 'log':
            if not config.state_path:
                raise ConfigError('no state_path is configured')
            for row in Store(config.state_path).recent(args.limit):
                print(json.dumps(row))
            return 0
        client = None if config.dry_run else _check(config)
        store = Store(config.state_path)
        worker = Worker(config, store, client)
        server = make_server(config, worker)
    except (TradovateError, OSError, sqlite3.Error) as exc:
        _log('could not start: %s' % exc)
        return 1
    unknown = store.recover()
    if unknown:
        _log('%d alert(s) may have reached the broker; check it' % unknown)
    _log(config.describe())
    signal.signal(signal.SIGTERM, _on_terminate)
    worker.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        worker.stop()
        store.close()
        _log('stopped. Working orders and positions are unchanged.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
