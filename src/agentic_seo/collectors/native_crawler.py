"""Native lightweight crawler: Source ``native_crawler`` (ADR-035).

One Source (``SourceType.CRAWLER``), four capabilities:

- ``http.page_fetch``: fetch a closed list of URLs (redirects followed, no discovery);
- ``crawl.page_inventory``: breadth-first crawl from start URLs (and optional sitemaps);
- ``crawl.robots``: fetch the robots.txt of the given URLs' origins;
- ``crawl.sitemap``: fetch sitemaps, following sitemap indexes (page URLs are not fetched).

Acquisition only (K-6): no normalized models. Every HTTP exchange is stored as **two**
RawArtifacts of the collection (N-1): the response body (byte-exact) and a JSON envelope
(request, status, headers, timing, ``body_sha256``). robots.txt and sitemaps used by a crawl are
stored in the crawl's own collection (K-2).

Semantics (K-3): any HTTP status received is data. Transport failures go to
``CoverageReport.failed_units``; URLs not requested by policy go to ``skipped_units``
(``robots_disallowed``, ``out_of_scope``, ``max_pages``, ``max_depth``, ``duplicate``).

Policy (N-2), all in the Collection ``request`` and hence in its ``request_fingerprint``:
scope = allowed hosts (default: the project domain and its ``www.`` twin); robots.txt is always
obeyed (no switch); rate limit per host ``1 / requests_per_second``, raised to ``Crawl-delay``
when larger; ``max_pages`` counts every non-robots request (pages, redirect hops, sitemaps);
``max_depth`` counts link hops from a start URL (redirect targets keep the depth of the URL
that redirected; sitemap URLs have depth 0); ``max_redirects`` per chain.
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import urldefrag, urljoin

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from agentic_seo import __version__
from agentic_seo.collectors.clock import Clock, SystemClock
from agentic_seo.collectors.http_transport import HttpRequest, HttpResponse, HttpTransport, TransportError
from agentic_seo.collectors.runner import (
    AcquisitionReport,
    AcquisitionRunner,
    RawSink,
    RawStore,
)
from agentic_seo.models import (
    Collection,
    CoverageReport,
    FailedUnit,
    Project,
    RawArtifact,
    SkippedUnit,
    Source,
    new_id,
)
from agentic_seo.models.enums import AcquisitionOutcome, CollectionMode, SkipReason, SourceType
from agentic_seo.web.content import (
    ContentDecodingError,
    decode_content_encoding,
    decode_text,
    gunzip_if_gzip,
    media_type,
)
from agentic_seo.web.links import extract_links
from agentic_seo.web.robots import MAX_ROBOTS_REDIRECTS, RobotsPolicy, product_token
from agentic_seo.web.sitemaps import SitemapKind, SitemapParseError, parse_sitemap_locations
from agentic_seo.web.urls import default_hosts, host_of, in_scope, normalize_url, origin_of, path_and_query

SOURCE_ID = "native_crawler"
PRODUCER_ID = "native_crawler"

HTTP_PAGE_FETCH = "http.page_fetch"
CRAWL_PAGE_INVENTORY = "crawl.page_inventory"
CRAWL_ROBOTS = "crawl.robots"
CRAWL_SITEMAP = "crawl.sitemap"
CAPABILITIES = (HTTP_PAGE_FETCH, CRAWL_PAGE_INVENTORY, CRAWL_ROBOTS, CRAWL_SITEMAP)

DEFAULT_USER_AGENT = f"agentic-seo-toolkit/{__version__}"
ENVELOPE_VERSION = "1.0"
ENVELOPE_CONTENT_TYPE = "application/json"

_HTML_TYPES = frozenset({"text/html", "application/xhtml+xml"})
_SUFFIXES = {
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "application/xml": ".xml",
    "text/xml": ".xml",
    "text/plain": ".txt",
    "application/json": ".json",
    "application/gzip": ".gz",
    "application/x-gzip": ".gz",
}

FIDELITY = {
    "byte_exact": ["body (stored as the body RawArtifact)", "status_code"],
    "library_observed": ["reason_phrase", "http_version", "headers"],
    "toolkit_observed": ["timing", "acquired_at"],
    "notes": (
        "Body = entity body after HTTP/1.1 transfer decoding, without content decoding "
        "(request sent with Accept-Encoding: identity). Headers as parsed by http.client: "
        "ISO-8859-1 decoded, trimmed, order and repetitions preserved; not the raw wire bytes."
    ),
}


def native_crawler_source() -> Source:
    return Source(
        id=SOURCE_ID,
        name="Native lightweight crawler",
        source_type=SourceType.CRAWLER,
        description="Toolkit HTTP fetcher and crawler (http.page_fetch, crawl.*), stdlib only.",
    )


class HttpAcquisitionRequest(BaseModel):
    """The ``Collection.request`` of every native crawler capability (all policy is explicit)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    urls: list[str] = Field(min_length=1)  # pages, start URLs, sitemap URLs or origins
    sitemap_urls: list[str] = Field(default_factory=list)  # crawl.page_inventory only
    allowed_hosts: list[str] = Field(min_length=1)
    user_agent: str = Field(default=DEFAULT_USER_AGENT, min_length=1)
    requests_per_second: float = Field(default=1.0, gt=0)
    max_pages: int = Field(default=500, ge=1)
    max_depth: int = Field(default=5, ge=0)
    timeout_seconds: float = Field(default=10.0, gt=0)
    max_body_bytes: int = Field(default=5 * 1024 * 1024, ge=1)
    max_redirects: int = Field(default=10, ge=0)

    @field_validator("urls", "sitemap_urls")
    @classmethod
    def _check_urls(cls, values: list[str]) -> list[str]:
        for value in values:
            if normalize_url(value) is None:
                raise ValueError(f"not a crawlable absolute http(s) URL: {value!r}")
        return values

    @field_validator("allowed_hosts")
    @classmethod
    def _check_hosts(cls, values: list[str]) -> list[str]:
        return sorted({h.strip().rstrip(".").lower() for h in values if h.strip()})

    @model_validator(mode="after")
    def _check_token(self) -> HttpAcquisitionRequest:
        if not product_token(self.user_agent):
            raise ValueError("user_agent must start with a product token (e.g. 'name/1.0')")
        return self


def _suffix(content_type: str | None) -> str | None:
    return _SUFFIXES.get(media_type(content_type))


@dataclass
class _Item:
    url: str
    depth: int
    hops: int


_SuccessHandler = Callable[[deque[_Item], _Item, HttpResponse], None]
"""Called for every 2xx response of a queue: may add URLs to the queue (or another one)."""


@dataclass
class _Engine:
    """One acquisition of one capability. Holds the frontier, robots cache and coverage."""

    capability: str
    request: HttpAcquisitionRequest
    transport: HttpTransport
    clock: Clock
    sink: RawSink
    token: str = ""
    allowed: frozenset[str] = frozenset()
    policies: dict[str, RobotsPolicy] = field(default_factory=dict)
    last_request: dict[str, float] = field(default_factory=dict)
    seen: set[str] = field(default_factory=set)
    recorded_skips: set[tuple[str, SkipReason]] = field(default_factory=set)
    skipped: list[SkippedUnit] = field(default_factory=list)
    failed: list[FailedUnit] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    obtained: int = 0
    budget_used: int = 0
    truncated: bool = False

    def __post_init__(self) -> None:
        self.token = product_token(self.request.user_agent)
        self.allowed = frozenset(self.request.allowed_hosts)

    # -- coverage -------------------------------------------------------------------------

    def skip(self, unit: str, reason: SkipReason) -> None:
        if (unit, reason) not in self.recorded_skips:
            self.recorded_skips.add((unit, reason))
            self.skipped.append(SkippedUnit(unit=unit, reason=reason))

    def report(self, expected_units: int | None) -> AcquisitionReport:
        if self.obtained > 0:
            outcome, message = AcquisitionOutcome.OK, None
        elif self.failed:
            outcome, message = self.failed[0].outcome, self.failed[0].message
        else:
            outcome, message = AcquisitionOutcome.OK_EMPTY, "no request was made (every unit skipped)"
        coverage = CoverageReport(
            expected_units=expected_units,
            obtained_units=self.obtained,
            failed_units=self.failed,
            skipped_units=self.skipped,
            truncated=self.truncated,
            truncation_reason="max_pages" if self.truncated else None,
            known_gaps=self.gaps,
        )
        return AcquisitionReport(outcome=outcome, coverage=coverage, message=message)

    # -- one HTTP exchange → two raws -------------------------------------------------------

    def _wait_turn(self, url: str) -> None:
        host = host_of(url)
        interval = 1.0 / self.request.requests_per_second
        policy = self.policies.get(origin_of(url))
        if policy is not None and policy.crawl_delay is not None:
            interval = max(interval, policy.crawl_delay)
        last = self.last_request.get(host)
        if last is not None:
            self.clock.sleep(last + interval - self.clock.monotonic())
        self.last_request[host] = self.clock.monotonic()

    def exchange(self, url: str, role: str) -> HttpResponse | None:
        self._wait_turn(url)
        request = HttpRequest(
            url=url,
            user_agent=self.request.user_agent,
            timeout_seconds=self.request.timeout_seconds,
            max_body_bytes=self.request.max_body_bytes,
        )
        started_at = self.clock.now()
        t0 = self.clock.monotonic()
        try:
            response = self.transport.send(request)
        except TransportError as exc:
            self.failed.append(FailedUnit(unit=url, outcome=exc.outcome, message=exc.message))
            return None
        elapsed_ms = round((self.clock.monotonic() - t0) * 1000, 3)
        finished_at = self.clock.now()
        self._store(request, response, role, started_at, finished_at, elapsed_ms)
        self.obtained += 1
        return response

    def _store(
        self,
        request: HttpRequest,
        response: HttpResponse,
        role: str,
        started_at: datetime,
        finished_at: datetime,
        elapsed_ms: float,
    ) -> None:
        content_type = response.header("Content-Type")
        meta = {"http_role": "body", "role": role, "url": request.url}
        self.sink.write(
            response.body,
            content_type=content_type,
            suffix=_suffix(content_type),
            acquired_at=finished_at,
            metadata=meta,
        )
        envelope = build_envelope(request, response, self.transport.id, started_at, finished_at, elapsed_ms)
        self.sink.write(
            json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            content_type=ENVELOPE_CONTENT_TYPE,
            suffix=".json",
            acquired_at=finished_at,
            metadata={**meta, "http_role": "envelope"},
        )

    def decoded_body(self, url: str, response: HttpResponse) -> bytes | None:
        try:
            return decode_content_encoding(
                response.body, response.header("Content-Encoding"), self.request.max_body_bytes
            )
        except ContentDecodingError as exc:
            self.gaps.append(f"{url}: body could not be decoded for inspection ({exc})")
            return None

    # -- robots ----------------------------------------------------------------------------

    def robots_for(self, url: str) -> RobotsPolicy:
        origin = origin_of(url)
        policy = self.policies.get(origin)
        if policy is None:
            policy = self._fetch_robots(origin)
            self.policies[origin] = policy
        return policy

    def _fetch_robots(self, origin: str) -> RobotsPolicy:
        url = f"{origin}/robots.txt"
        for _ in range(MAX_ROBOTS_REDIRECTS + 1):
            response = self.exchange(url, role="robots")
            if response is None:
                return RobotsPolicy.from_response(None, b"", self.token)
            location = response.header("Location")
            if 300 <= response.status_code < 400 and location:
                target = normalize_url(location, base=url)
                if target is None or not in_scope(target, self.allowed):
                    self.gaps.append(f"{url}: robots.txt redirects out of scope; treated as unreachable")
                    return RobotsPolicy.from_response(None, b"", self.token)
                url = target
                continue
            body = self.decoded_body(url, response)
            if body is None:
                return RobotsPolicy.from_response(None, b"", self.token)
            return RobotsPolicy.from_response(response.status_code, body, self.token)
        self.gaps.append(f"{origin}/robots.txt: more than {MAX_ROBOTS_REDIRECTS} redirects; treated as unavailable")
        return RobotsPolicy.too_many_redirects()

    # -- frontier ----------------------------------------------------------------------------

    def enqueue(self, queue: deque[_Item], href: str, base: str | None, depth: int, hops: int) -> None:
        url = normalize_url(href, base)
        if url is None:
            return  # not an http(s) URL (mailto:, javascript:, …): not a crawl unit
        if url in self.seen:
            variant = urldefrag(urljoin(base, href.strip()) if base else href.strip()).url
            if variant != url:
                self.skip(variant, SkipReason.DUPLICATE)
            return
        if not in_scope(url, self.allowed):
            self.skip(url, SkipReason.OUT_OF_SCOPE)
            return
        if depth > self.request.max_depth:
            self.skip(url, SkipReason.MAX_DEPTH)
            return
        self.seen.add(url)
        queue.append(_Item(url, depth, hops))

    def drain(self, queue: deque[_Item], role: str, on_success: _SuccessHandler | None) -> None:
        while queue:
            item = queue.popleft()
            if self.budget_used >= self.request.max_pages:
                self.truncated = True
                self.skip(item.url, SkipReason.MAX_PAGES)
                continue
            if not self.robots_for(item.url).allows(path_and_query(item.url)):
                self.skip(item.url, SkipReason.ROBOTS_DISALLOWED)
                continue
            self.budget_used += 1
            response = self.exchange(item.url, role=role)
            if response is None:
                continue
            location = response.header("Location")
            if 300 <= response.status_code < 400 and location:
                if item.hops + 1 > self.request.max_redirects:
                    self.gaps.append(f"{item.url}: redirect chain longer than max_redirects; target not requested")
                    continue
                self.enqueue(queue, location, item.url, item.depth, item.hops + 1)
            elif 200 <= response.status_code < 300 and on_success is not None:
                on_success(queue, item, response)


def build_envelope(
    request: HttpRequest,
    response: HttpResponse,
    transport_id: str,
    started_at: datetime,
    finished_at: datetime,
    elapsed_ms: float,
) -> dict[str, Any]:
    """HTTP envelope (N-1). References the body only by ``body_sha256``."""
    return {
        "envelope_version": ENVELOPE_VERSION,
        "requested_url": request.url,
        "method": request.method,
        "user_agent": request.user_agent,
        "request_headers": [list(h) for h in request.headers()],
        "status_code": response.status_code,
        "reason_phrase": response.reason_phrase,
        "http_version": response.http_version,
        "headers": [list(h) for h in response.headers],
        "location": response.header("Location"),
        "content_encoding": response.header("Content-Encoding"),
        "acquired_at": finished_at.isoformat(),
        "timing": {
            "started_at": started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "elapsed_ms": elapsed_ms,
        },
        "body_sha256": hashlib.sha256(response.body).hexdigest(),
        "body_size": len(response.body),
        "truncated": response.body_truncated,
        "transport": transport_id,
        "fidelity": FIDELITY,
    }


@dataclass
class _HttpTask:
    """``AcquisitionTask`` for one native crawler capability."""

    capability: str
    request: HttpAcquisitionRequest
    transport: HttpTransport
    clock: Clock

    def acquire(self, project: Project, collection: Collection, sink: RawSink) -> AcquisitionReport:
        engine = _Engine(self.capability, self.request, self.transport, self.clock, sink)
        if self.capability == CRAWL_ROBOTS:
            return self._robots(engine)
        if self.capability == CRAWL_SITEMAP:
            self._sitemaps(engine, self.request.urls, pages=None)
            return engine.report(expected_units=None)
        if self.capability == HTTP_PAGE_FETCH:
            queue: deque[_Item] = deque()
            for url in self.request.urls:
                engine.enqueue(queue, url, None, 0, 0)
            engine.drain(queue, role="page", on_success=None)
            return engine.report(expected_units=len(self.request.urls))
        # crawl.page_inventory
        pages: deque[_Item] = deque()
        self._sitemaps(engine, self.request.sitemap_urls, pages=pages)
        for url in self.request.urls:
            engine.enqueue(pages, url, None, 0, 0)
        engine.drain(pages, role="page", on_success=_LinkFollower(engine))
        return engine.report(expected_units=None)

    def _robots(self, engine: _Engine) -> AcquisitionReport:
        origins: list[str] = []
        for url in self.request.urls:
            normalized = normalize_url(url)
            assert normalized is not None  # validated by HttpAcquisitionRequest
            if not in_scope(normalized, engine.allowed):
                engine.skip(normalized, SkipReason.OUT_OF_SCOPE)
            elif origin_of(normalized) not in origins:
                origins.append(origin_of(normalized))
        for origin in origins:
            engine.robots_for(origin)
        return engine.report(expected_units=len(origins))

    def _sitemaps(self, engine: _Engine, urls: list[str], pages: deque[_Item] | None) -> None:
        queue: deque[_Item] = deque()
        for url in urls:
            engine.enqueue(queue, url, None, 0, 0)
        engine.drain(queue, role="sitemap", on_success=_SitemapFollower(engine, pages))


@dataclass
class _LinkFollower:
    """Frontier building only (N-4): links become candidate URLs, never normalized models."""

    engine: _Engine

    def __call__(self, queue: deque[_Item], item: _Item, response: HttpResponse) -> None:
        content_type = response.header("Content-Type")
        if media_type(content_type) not in _HTML_TYPES:
            return
        body = self.engine.decoded_body(item.url, response)
        if body is None:
            return
        base_href, links = extract_links(decode_text(body, content_type))
        base = normalize_url(base_href, item.url) if base_href else item.url
        for link in links:
            self.engine.enqueue(queue, link.href, base or item.url, item.depth + 1, 0)


@dataclass
class _SitemapFollower:
    """Follows sitemap indexes; for a crawl, adds sitemap page URLs to the page frontier (depth 0)."""

    engine: _Engine
    pages: deque[_Item] | None

    def __call__(self, queue: deque[_Item], item: _Item, response: HttpResponse) -> None:
        body = self.engine.decoded_body(item.url, response)
        if body is None:
            return
        try:
            xml = gunzip_if_gzip(body, self.engine.request.max_body_bytes)
            found = parse_sitemap_locations(xml)
        except (ContentDecodingError, SitemapParseError) as exc:
            self.engine.gaps.append(f"{item.url}: sitemap could not be parsed ({exc})")
            return
        if found.kind is SitemapKind.INDEX:
            for loc in found.locations:
                self.engine.enqueue(queue, loc, item.url, 0, 0)
        elif self.pages is not None:
            for loc in found.locations:
                self.engine.enqueue(self.pages, loc, item.url, 0, 0)


class NativeCrawler:
    """Collector for Source ``native_crawler``. Conforms to ``protocols.Collector``."""

    source_type = SourceType.CRAWLER

    def __init__(self, store: RawStore, transport: HttpTransport, clock: Clock | None = None) -> None:
        self.store = store
        self.transport = transport
        self.clock = clock or SystemClock()
        self.runner = AcquisitionRunner(store, producer_id=PRODUCER_ID, producer_version=__version__)

    def new_collection(
        self,
        project: Project,
        capability: str,
        urls: list[str],
        **policy: Any,
    ) -> Collection:
        """A ``requested`` Collection with every policy value explicit in its ``request``."""
        if capability not in CAPABILITIES:
            raise ValueError(f"unknown native_crawler capability {capability!r}")
        policy.setdefault("allowed_hosts", default_hosts(project.domain))
        request = HttpAcquisitionRequest(urls=urls, **policy)
        return Collection(
            id=new_id("col"),
            project_id=project.id,
            source_id=SOURCE_ID,
            capability_id=capability,
            mode=CollectionMode.CRAWL,
            requested_at=self.clock.now(),
            request=request.model_dump(mode="json"),
        )

    def acquire(self, project: Project, collection: Collection) -> tuple[Collection, list[RawArtifact]]:
        if collection.source_id != SOURCE_ID:
            raise ValueError(f"collection {collection.id} is for source {collection.source_id!r}")
        if collection.capability_id not in CAPABILITIES:
            raise ValueError(f"unknown native_crawler capability {collection.capability_id!r}")
        request = HttpAcquisitionRequest.model_validate(collection.request)
        task = _HttpTask(collection.capability_id, request, self.transport, self.clock)
        return self.runner.run(project, collection, task, clock_now=self.clock.now())

    def collect(self, project: Project, collection: Collection) -> list[RawArtifact]:
        return self.acquire(project, collection)[1]
