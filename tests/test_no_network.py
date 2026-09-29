"""T-17: the test suite never touches the real network (ADR-035).

``conftest.py`` blocks sockets and DNS for every test not marked ``network``. The block raises
a ``RuntimeError`` (not an ``OSError``) so a transport cannot mistake it for a transport failure:
any accidental real request fails the test loudly instead of producing a plausible outcome.
"""

from __future__ import annotations

import os
import socket
import urllib.request

import pytest

from agentic_seo.collectors.http_transport import HttpRequest, StdlibHttpTransport, TransportError
from agentic_seo.collectors.native_crawler import DEFAULT_USER_AGENT


def _request(url: str = "https://example.com/") -> HttpRequest:
    return HttpRequest(url=url, user_agent=DEFAULT_USER_AGENT, timeout_seconds=5.0, max_body_bytes=1024)


def test_socket_and_dns_are_blocked() -> None:
    with pytest.raises(RuntimeError, match="T-17"):
        socket.create_connection(("example.com", 443), timeout=1)
    with pytest.raises(RuntimeError, match="T-17"):
        socket.getaddrinfo("example.com", 443)
    with pytest.raises(RuntimeError, match="T-17"):
        socket.socket().connect(("127.0.0.1", 9))


def test_urllib_cannot_reach_the_network() -> None:
    with pytest.raises(RuntimeError, match="T-17"):
        urllib.request.urlopen("http://example.com/", timeout=1)


def test_real_transport_fails_loudly_not_as_a_transport_outcome() -> None:
    with pytest.raises(RuntimeError, match="T-17") as info:
        StdlibHttpTransport().send(_request())
    assert not isinstance(info.value, TransportError | OSError)


@pytest.mark.network
@pytest.mark.skipif(os.environ.get("AGENTIC_SEO_NETWORK_TESTS") != "1", reason="real network disabled (T-17)")
def test_real_transport_against_example_com() -> None:  # pragma: no cover - opt-in only
    response = StdlibHttpTransport().send(_request())
    assert 100 <= response.status_code <= 599
    assert response.http_version.startswith("HTTP/")
