"""Uncertain responses must never invite a blind repeat of a write."""

import io
import urllib.error
from http.client import IncompleteRead
from unittest.mock import MagicMock, patch

import pytest

from tradovate_client._http import Transport
from tradovate_client.errors import RequestError, ServerError, TransportError


@pytest.mark.parametrize(
    'failure', ['json', 'utf8', 'empty', 'reset', 'incomplete', '503']
)
@pytest.mark.parametrize('method', ['POST', 'GET'])
def test_uncertain_response_preserves_write_ambiguity(failure, method):
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.headers = {}
    response.read.return_value = {'json': b'<html>', 'utf8': b'\xff', 'empty': b''}.get(
        failure, b'{}'
    )
    if failure == 'reset':
        response.read.side_effect = ConnectionResetError('lost response')
    if failure == 'incomplete':
        response.read.side_effect = IncompleteRead(b'{', 10)
    with patch('urllib.request.urlopen', return_value=response) as send:
        if failure == '503':
            send.side_effect = urllib.error.HTTPError(
                'https://example.test', 503, 'unavailable', {}, io.BytesIO(b'{}')
            )
        transport = Transport(
            'https://example.test',
            retries=2 if method == 'POST' else 0,
            sleep=lambda _: None,
        )
        if failure == 'empty' and method == 'GET':
            assert transport.request(method, '/order/placeorder') is None
        else:
            expected = (
                ServerError if failure == '503' and method == 'GET' else TransportError
            )
            with pytest.raises(expected) as caught:
                transport.request(method, '/order/placeorder')
            if expected is TransportError:
                assert caught.value.ambiguous is (method == 'POST')
            assert caught.value.endpoint == '/order/placeorder'
            if failure == '503':
                assert caught.value.status == 503
        assert send.call_count == 1


def test_explicit_refusal_is_still_a_request_error():
    with patch(
        'urllib.request.urlopen',
        side_effect=urllib.error.HTTPError(
            'https://example.test', 400, 'bad', {}, io.BytesIO(b'{}')
        ),
    ):
        with pytest.raises(RequestError):
            Transport('https://example.test').request('POST', '/order/placeorder')
