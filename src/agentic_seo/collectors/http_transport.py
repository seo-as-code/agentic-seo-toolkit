"""HTTP transport contract (ADR-035, K-1): ``HttpTransport`` + real + fake implementations.

A transport sends **one** request and returns **one** response. It never follows redirects,
never decodes ``Content-Encoding`` and never interprets the status: 200, 301, 404 and 500 are
all responses (data). Only failures to obtain a response raise ``TransportError`` carrying an
``AcquisitionOutcome`` (``timeout``, ``source_unavailable`` for DNS, connection and TLS
failures, ``malformed_response`` for an unparsable HTTP response).

Fidelity of a ``HttpResponse`` (documented in the HTTP envelope, ADR-035 N-1):

- ``body``: **byte-exact** entity body as delivered after HTTP/1.1 transfer decoding (chunked),
  with no content decoding (the request sends ``Accept-Encoding: identity``; if a server still
  compresses, the compressed bytes are kept and ``Content-Encoding`` says so). Cut at
  ``max_body_bytes`` (``body_truncated``).
- ``status_code``: exact. ``reason_phrase``, ``http_version`` and ``headers``: **observed by the
  HTTP library** (``http.client``): header names and values decoded as ISO-8859-1 and trimmed;
  order and repeated headers preserved; not the raw wire bytes.
"""

from __future__ import annotations

import http.client
import socket
import ssl
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import urlsplit

from agentic_seo.models.enums import AcquisitionOutcome

Headers = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class HttpRequest:
    url: str  # absolute, already normalised
    user_agent: str
    timeout_seconds: float
    max_body_bytes: int
    method: str = "GET"

    def headers(self) -> Headers:
        return (
            ("User-Agent", self.user_agent),
            ("Accept", "*/*"),
            ("Accept-Encoding", "identity"),
            ("Connection", "close"),
        )


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    reason_phrase: str
    http_version: str
    headers: Headers
    body: bytes
    body_truncated: bool = False

    def header(self, name: str) -> str | None:
        """First value of header ``name`` (case-insensitive)."""
        lowered = name.lower()
        return next((value for key, value in self.headers if key.lower() == lowered), None)


class TransportError(Exception):
    """No HTTP response was obtained. ``outcome`` is a transport-level ``AcquisitionOutcome``."""

    def __init__(self, outcome: AcquisitionOutcome, message: str) -> None:
        super().__init__(message)
        self.outcome = outcome
        self.message = message


class HttpTransport(Protocol):
    id: str

    def send(self, request: HttpRequest) -> HttpResponse: ...


class _Connection(Protocol):
    def request(self, method: str, url: str, body: None = None, headers: Mapping[str, str] = ...) -> None: ...

    def getresponse(self) -> http.client.HTTPResponse: ...

    def close(self) -> None: ...


ConnectionFactory = Callable[[str, str, int | None, float], _Connection]


def _default_connection(scheme: str, host: str, port: int | None, timeout: float) -> _Connection:
    if scheme == "https":
        return http.client.HTTPSConnection(host, port, timeout=timeout, context=ssl.create_default_context())
    return http.client.HTTPConnection(host, port, timeout=timeout)


_VERSIONS = {9: "HTTP/0.9", 10: "HTTP/1.0", 11: "HTTP/1.1"}


class StdlibHttpTransport:
    """Real transport on ``http.client`` (stdlib only, ADR-035 N-3). No redirects, no decoding."""

    id = "stdlib-http.client"

    def __init__(self, connection_factory: ConnectionFactory = _default_connection) -> None:
        self._connect = connection_factory

    def send(self, request: HttpRequest) -> HttpResponse:
        parts = urlsplit(request.url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError(f"not an absolute http(s) URL: {request.url!r}")
        target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        connection = self._connect(parts.scheme, parts.hostname, parts.port, request.timeout_seconds)
        try:
            connection.request(request.method, target, headers=dict(request.headers()))
            response = connection.getresponse()
            body = response.read(request.max_body_bytes + 1)
            return HttpResponse(
                status_code=response.status,
                reason_phrase=response.reason,
                http_version=_VERSIONS.get(response.version, f"HTTP/{response.version}"),
                headers=tuple(response.getheaders()),
                body=body[: request.max_body_bytes],
                body_truncated=len(body) > request.max_body_bytes,
            )
        except TimeoutError as exc:
            raise TransportError(AcquisitionOutcome.TIMEOUT, f"timeout: {exc}") from exc
        except socket.gaierror as exc:
            raise TransportError(AcquisitionOutcome.SOURCE_UNAVAILABLE, f"dns: {exc}") from exc
        except ssl.SSLError as exc:
            raise TransportError(AcquisitionOutcome.SOURCE_UNAVAILABLE, f"tls: {exc}") from exc
        except http.client.HTTPException as exc:
            raise TransportError(AcquisitionOutcome.MALFORMED_RESPONSE, f"http: {exc!r}") from exc
        except OSError as exc:
            raise TransportError(AcquisitionOutcome.SOURCE_UNAVAILABLE, f"connection: {exc}") from exc
        finally:
            connection.close()


@dataclass(frozen=True)
class FakeRoute:
    """A canned answer for one URL: a response, or a transport failure."""

    response: HttpResponse | None = None
    failure: TransportError | None = None


@dataclass
class FakeTransport:
    """Fixture transport: answers from a URL → ``FakeRoute`` table; unknown URLs → 404.

    Records every request in ``requests`` so tests can assert what was (not) fetched.
    """

    routes: dict[str, FakeRoute] = field(default_factory=dict)
    requests: list[HttpRequest] = field(default_factory=list)
    id: str = "fake"

    def add(
        self,
        url: str,
        status: int = 200,
        body: bytes = b"",
        headers: Headers = (),
        reason: str = "",
    ) -> None:
        self.routes[url] = FakeRoute(
            response=HttpResponse(
                status_code=status,
                reason_phrase=reason or http.client.responses.get(status, ""),
                http_version="HTTP/1.1",
                headers=headers,
                body=body,
            )
        )

    def fail(self, url: str, outcome: AcquisitionOutcome, message: str = "simulated") -> None:
        self.routes[url] = FakeRoute(failure=TransportError(outcome, message))

    def send(self, request: HttpRequest) -> HttpResponse:
        self.requests.append(request)
        route = self.routes.get(request.url)
        if route is None:
            return HttpResponse(404, "Not Found", "HTTP/1.1", (("Content-Type", "text/plain"),), b"not found")
        if route.failure is not None:
            raise route.failure
        assert route.response is not None
        body = route.response.body
        if len(body) > request.max_body_bytes:
            return HttpResponse(
                route.response.status_code,
                route.response.reason_phrase,
                route.response.http_version,
                route.response.headers,
                body[: request.max_body_bytes],
                body_truncated=True,
            )
        return route.response
