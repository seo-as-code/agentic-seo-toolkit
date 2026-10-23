"""Phase 1B.2: native crawler, HTTP transport and acquisition runner (ADR-035).

Every test uses ``FakeTransport`` (or a fake ``http.client`` connection) and a fake clock:
no network (T-17), no waiting. Synthetic site on example.com only.
"""

from __future__ import annotations

import gzip
import http.client
import json
import socket
import ssl
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from agentic_seo.collectors.http_transport import (
    FakeTransport,
    HttpRequest,
    StdlibHttpTransport,
    TransportError,
)
from agentic_seo.collectors.native_crawler import (
    CRAWL_PAGE_INVENTORY,
    CRAWL_ROBOTS,
    CRAWL_SITEMAP,
    DEFAULT_USER_AGENT,
    HTTP_PAGE_FETCH,
    SOURCE_ID,
    HttpAcquisitionRequest,
    NativeCrawler,
    native_crawler_source,
)
from agentic_seo.collectors.runner import AcquisitionReport, AcquisitionRunner, RawSink, terminal_status
from agentic_seo.models import Collection, CoverageReport, FailedUnit, Project, RawArtifact, SkippedUnit
from agentic_seo.models.enums import AcquisitionOutcome, CollectionMode, CollectionStatus, SkipReason, SourceType
from agentic_seo.protocols import Collector
from agentic_seo.storage.filesystem import FilesystemRepository

T0 = datetime(2026, 9, 29, 8, 0, tzinfo=UTC)
SITE = "https://example.com"
HTML = (("Content-Type", "text/html; charset=utf-8"),)
TEXT = (("Content-Type", "text/plain"),)
XML = (("Content-Type", "application/xml"),)
ALLOW_ALL = b"User-agent: *\nDisallow:\n"


class FakeClock:
    """Deterministic clock: ``sleep`` advances time instead of waiting."""

    def __init__(self) -> None:
        self.elapsed = 0.0
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return T0 + timedelta(seconds=self.elapsed)

    def monotonic(self) -> float:
        return self.elapsed

    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            self.sleeps.append(round(seconds, 6))
            self.elapsed += seconds


@pytest.fixture
def project() -> Project:
    return Project(id="prj_web", name="Synthetic", domain="example.com", confidentiality="anonymized")


@pytest.fixture
def repo(tmp_path: Path) -> FilesystemRepository:
    return FilesystemRepository(tmp_path / "data", "prj_web")


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def transport() -> FakeTransport:
    fake = FakeTransport()
    fake.add(f"{SITE}/robots.txt", body=ALLOW_ALL, headers=TEXT)
    return fake


def crawler(repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock) -> NativeCrawler:
    return NativeCrawler(repo, transport, clock)


def page(*links: str, extra: str = "") -> bytes:
    anchors = "".join(f'<a href="{href}">x</a>' for href in links)
    return f"<html><head>{extra}</head><body>{anchors}</body></html>".encode()


def run(
    repo: FilesystemRepository,
    transport: FakeTransport,
    clock: FakeClock,
    project: Project,
    capability: str,
    urls: list[str],
    **policy: Any,
) -> tuple[Collection, list[RawArtifact]]:
    c = crawler(repo, transport, clock)
    return c.acquire(project, c.new_collection(project, capability, urls, **policy))


def envelopes(raws: list[RawArtifact], repo: FilesystemRepository) -> list[dict[str, Any]]:
    return [json.loads(repo.read_raw_bytes(r)) for r in raws if r.metadata.get("http_role") == "envelope"]


def fetched(transport: FakeTransport) -> list[str]:
    return [r.url for r in transport.requests]


def skips(collection: Collection) -> set[tuple[str, SkipReason]]:
    assert collection.coverage is not None
    return {(s.unit, s.reason) for s in collection.coverage.skipped_units}


# -- source, request, contract -----------------------------------------------------------------


def test_source_is_native_crawler_with_crawler_type() -> None:
    source = native_crawler_source()
    assert source.id == SOURCE_ID == "native_crawler"
    assert source.source_type is SourceType.CRAWLER
    assert "website" not in {t.value for t in SourceType}


def test_native_crawler_conforms_to_collector_protocol(
    repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    collector: Collector = crawler(repo, transport, clock)
    assert collector.source_type is SourceType.CRAWLER


def test_request_defaults_are_the_approved_policy(project: Project, repo: FilesystemRepository) -> None:
    col = crawler(repo, FakeTransport(), FakeClock()).new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    assert col.request == {
        "urls": [f"{SITE}/"],
        "sitemap_urls": [],
        "allowed_hosts": ["example.com", "www.example.com"],
        "user_agent": DEFAULT_USER_AGENT,
        "requests_per_second": 1.0,
        "max_pages": 500,
        "max_depth": 5,
        "timeout_seconds": 10.0,
        "max_body_bytes": 5 * 1024 * 1024,
        "max_redirects": 10,
    }
    assert col.source_id == SOURCE_ID and col.capability_id == CRAWL_PAGE_INVENTORY
    assert col.mode is CollectionMode.CRAWL and col.import_metadata is None  # ADR-040
    assert col.status is CollectionStatus.REQUESTED


def test_policy_is_part_of_the_request_fingerprint(project: Project, repo: FilesystemRepository) -> None:
    c = crawler(repo, FakeTransport(), FakeClock())
    base = c.new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    same = c.new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    fewer = c.new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], max_pages=10)
    other_ua = c.new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], user_agent="other/1.0")
    assert base.request_fingerprint == same.request_fingerprint
    assert len({base.request_fingerprint, fewer.request_fingerprint, other_ua.request_fingerprint}) == 3


def test_request_validation(project: Project, repo: FilesystemRepository) -> None:
    c = crawler(repo, FakeTransport(), FakeClock())
    with pytest.raises(ValidationError):
        c.new_collection(project, CRAWL_PAGE_INVENTORY, ["mailto:a@example.com"])
    with pytest.raises(ValidationError):
        c.new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], max_pages=0)
    with pytest.raises(ValidationError):
        c.new_collection(project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], respect_robots=False)  # no such switch
    with pytest.raises(ValueError, match="unknown native_crawler capability"):
        c.new_collection(project, "serp.snapshot", [f"{SITE}/"])
    with pytest.raises(ValidationError):
        HttpAcquisitionRequest(urls=[f"{SITE}/"], allowed_hosts=["example.com"], user_agent="/1.0")


def test_acquire_rejects_foreign_source_or_capability(project: Project, repo: FilesystemRepository) -> None:
    c = crawler(repo, FakeTransport(), FakeClock())
    good = c.new_collection(project, HTTP_PAGE_FETCH, [f"{SITE}/"])
    with pytest.raises(ValueError, match="is for source"):
        c.acquire(project, good.model_copy(update={"source_id": "gsc"}))
    bad_capability = Collection.model_validate(
        {**good.model_dump(exclude={"request_fingerprint"}), "capability_id": "x.y"}
    )
    with pytest.raises(ValueError, match="unknown native_crawler capability"):
        c.acquire(project, bad_capability)


# -- http.page_fetch: raws, envelope, lifecycle, provenance -----------------------------------------


def test_page_fetch_stores_body_and_envelope_per_exchange(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    body = page("/b")
    transport.add(f"{SITE}/a", body=body, headers=(*HTML, ("Set-Cookie", "a=1"), ("Set-Cookie", "b=2")))
    col, raws = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/a"])

    assert fetched(transport) == [f"{SITE}/robots.txt", f"{SITE}/a"]  # no discovery in page_fetch
    assert len(raws) == 4  # (robots + page) x (body + envelope)
    assert [r.metadata["http_role"] for r in raws] == ["body", "envelope", "body", "envelope"]
    assert [r.metadata["role"] for r in raws] == ["robots", "robots", "page", "page"]

    page_body, page_env = raws[2], raws[3]
    assert repo.read_raw_bytes(page_body) == body  # byte-exact
    assert page_body.content_type == "text/html; charset=utf-8"
    assert repo.raw_path(page_body).name == f"{page_body.raw_hash}.html"
    env = json.loads(repo.read_raw_bytes(page_env))
    assert page_env.content_type == "application/json"
    assert env["requested_url"] == f"{SITE}/a"
    assert env["method"] == "GET" and env["user_agent"] == DEFAULT_USER_AGENT
    assert ["Accept-Encoding", "identity"] in env["request_headers"]
    assert env["status_code"] == 200 and env["reason_phrase"] == "OK" and env["http_version"] == "HTTP/1.1"
    assert env["headers"] == [
        ["Content-Type", "text/html; charset=utf-8"],
        ["Set-Cookie", "a=1"],
        ["Set-Cookie", "b=2"],
    ]
    assert env["body_sha256"] == page_body.raw_hash  # the envelope references the body by hash
    assert env["body_size"] == len(body) and env["truncated"] is False
    assert env["location"] is None and env["transport"] == "fake"
    assert set(env["timing"]) == {"started_at", "finished_at", "elapsed_ms"}
    assert env["acquired_at"] == env["timing"]["finished_at"]
    assert "byte_exact" in env["fidelity"] and "library_observed" in env["fidelity"]

    assert col.status is CollectionStatus.COMPLETE
    assert col.attempts[-1].outcome is AcquisitionOutcome.OK
    assert col.raw_artifact_ids == [r.id for r in raws]
    assert col.coverage == CoverageReport(expected_units=1, obtained_units=2)


def test_raws_live_under_the_collection_with_acquisition_provenance(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/a", body=page(), headers=HTML)
    col, raws = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/a"])
    raw_dir = (repo.root / "collections" / col.id / "raw").resolve()
    for raw in raws:
        assert repo.raw_path(raw).parent == raw_dir
        assert raw.collection_id == col.id and raw.source_id == SOURCE_ID
        assert raw.provenance.run_id is None
        assert raw.provenance.collection_ids == [col.id]
        assert raw.provenance.raw_artifact_ids == [raw.id]
        assert raw.provenance.steps[0].producer_id == "native_crawler"
        assert raw.acquired_at == raw.provenance.steps[0].executed_at
    assert not (repo.root / "runs").exists()
    history = [
        repo.get(Collection, col.id, revision=n).status for n in range(1, repo.revisions(Collection, col.id) + 1)
    ]
    assert history[0] is CollectionStatus.REQUESTED
    assert history[-1] is CollectionStatus.COMPLETE
    assert set(history[1:-1]) == {CollectionStatus.ACQUIRING}


def test_http_statuses_are_data_not_failures(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/gone", status=404, body=b"nope", headers=TEXT)
    transport.add(f"{SITE}/boom", status=500, body=b"err", headers=TEXT)
    transport.add(f"{SITE}/ok", body=page(), headers=HTML)
    col, raws = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/gone", f"{SITE}/boom", f"{SITE}/ok"])
    assert col.status is CollectionStatus.COMPLETE
    assert col.coverage is not None and col.coverage.failed_units == []
    assert [e["status_code"] for e in envelopes(raws, repo)] == [200, 404, 500, 200]


def test_transport_failure_is_a_failed_unit_and_makes_the_collection_partial(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/ok", body=page(), headers=HTML)
    transport.fail(f"{SITE}/slow", AcquisitionOutcome.TIMEOUT, "read timed out")
    col, raws = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/ok", f"{SITE}/slow"])
    assert col.status is CollectionStatus.PARTIAL
    assert col.attempts[-1].outcome is AcquisitionOutcome.OK
    assert col.coverage is not None
    assert col.coverage.failed_units == [
        FailedUnit(unit=f"{SITE}/slow", outcome=AcquisitionOutcome.TIMEOUT, message="read timed out")
    ]
    assert len(raws) == 4  # nothing stored for the failed exchange


def test_unreachable_origin_fails_the_collection(
    project: Project, repo: FilesystemRepository, clock: FakeClock
) -> None:
    transport = FakeTransport()
    transport.fail(f"{SITE}/robots.txt", AcquisitionOutcome.SOURCE_UNAVAILABLE, "dns: name not known")
    col, raws = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/a"])
    assert col.status is CollectionStatus.FAILED
    assert col.attempts[-1].outcome is AcquisitionOutcome.SOURCE_UNAVAILABLE
    assert raws == [] and col.raw_artifact_ids == []
    assert skips(col) == {(f"{SITE}/a", SkipReason.ROBOTS_DISALLOWED)}  # unreachable robots → disallow all
    assert fetched(transport) == [f"{SITE}/robots.txt"]


# -- robots in the crawl ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "page_fetched"),
    [(200, False), (404, True), (410, True), (429, False), (500, False), (503, False)],
)
def test_robots_status_semantics(
    project: Project, repo: FilesystemRepository, clock: FakeClock, status: int, page_fetched: bool
) -> None:
    transport = FakeTransport()
    transport.add(f"{SITE}/robots.txt", status=status, body=b"User-agent: *\nDisallow: /", headers=TEXT)
    transport.add(f"{SITE}/a", body=page(), headers=HTML)
    col, _ = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/a"])
    assert (f"{SITE}/a" in fetched(transport)) is page_fetched
    assert ((f"{SITE}/a", SkipReason.ROBOTS_DISALLOWED) in skips(col)) is (not page_fetched)
    assert col.status is CollectionStatus.COMPLETE  # a robots.txt response is data, even a 5xx


def test_robots_redirect_in_scope_is_followed_and_out_of_scope_is_unreachable(
    project: Project, repo: FilesystemRepository, clock: FakeClock
) -> None:
    transport = FakeTransport()
    transport.add(f"{SITE}/robots.txt", status=301, headers=(("Location", "https://www.example.com/robots.txt"),))
    transport.add("https://www.example.com/robots.txt", body=b"User-agent: *\nDisallow: /private", headers=TEXT)
    transport.add(f"{SITE}/private", body=page(), headers=HTML)
    transport.add(f"{SITE}/public", body=page(), headers=HTML)
    col, _ = run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/private", f"{SITE}/public"])
    assert skips(col) == {(f"{SITE}/private", SkipReason.ROBOTS_DISALLOWED)}
    assert f"{SITE}/public" in fetched(transport)

    other = FakeTransport()
    other.add(f"{SITE}/robots.txt", status=302, headers=(("Location", "https://cdn.example.org/robots.txt"),))
    col2, _ = run(repo, other, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/public"])
    assert "https://cdn.example.org/robots.txt" not in fetched(other)
    assert skips(col2) == {(f"{SITE}/public", SkipReason.ROBOTS_DISALLOWED)}
    assert col2.coverage is not None and any("out of scope" in gap for gap in col2.coverage.known_gaps)


def test_rate_limit_and_crawl_delay(project: Project, repo: FilesystemRepository, clock: FakeClock) -> None:
    transport = FakeTransport()
    transport.add(f"{SITE}/robots.txt", body=b"User-agent: *\nCrawl-delay: 3\n", headers=TEXT)
    for name in ("a", "b"):
        transport.add(f"{SITE}/{name}", body=page(), headers=HTML)
    run(repo, transport, clock, project, HTTP_PAGE_FETCH, [f"{SITE}/a", f"{SITE}/b"])
    assert clock.sleeps == [3.0, 3.0]  # once robots.txt is known, Crawl-delay (3 s) replaces 1 req/s

    clock2 = FakeClock()
    transport2 = FakeTransport()
    transport2.add(f"{SITE}/robots.txt", body=ALLOW_ALL, headers=TEXT)
    run(repo, transport2, clock2, project, HTTP_PAGE_FETCH, [f"{SITE}/a", f"{SITE}/b"], requests_per_second=4)
    assert clock2.sleeps == [0.25, 0.25]


# -- crawl.page_inventory -----------------------------------------------------------------------------


def build_site(transport: FakeTransport) -> None:
    transport.add(f"{SITE}/robots.txt", body=b"User-agent: *\nDisallow: /private\n", headers=TEXT)
    transport.add(
        f"{SITE}/",
        body=page(
            "/a",
            "b",
            "/private/x",
            "https://other.example.org/x",
            "mailto:team@example.com",
            "/a#top",
            "https://EXAMPLE.com/a",
            "https://www.example.com/w",
        ),
        headers=HTML,
    )
    transport.add(f"{SITE}/a", body=page("/c", "/"), headers=HTML)
    transport.add(f"{SITE}/b", body=b"%PDF-1.4", headers=(("Content-Type", "application/pdf"),))
    transport.add(f"{SITE}/c", body=page("/d"), headers=HTML)
    transport.add(f"{SITE}/d", body=page(), headers=HTML)
    transport.add("https://www.example.com/robots.txt", body=ALLOW_ALL, headers=TEXT)
    transport.add("https://www.example.com/w", body=page(), headers=HTML)


def test_crawl_bfs_scope_robots_and_duplicates(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    build_site(transport)
    col, raws = run(repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    assert fetched(transport) == [
        f"{SITE}/robots.txt",
        f"{SITE}/",
        f"{SITE}/a",
        f"{SITE}/b",
        "https://www.example.com/robots.txt",
        "https://www.example.com/w",
        f"{SITE}/c",
        f"{SITE}/d",
    ]
    assert skips(col) == {
        (f"{SITE}/private/x", SkipReason.ROBOTS_DISALLOWED),
        ("https://other.example.org/x", SkipReason.OUT_OF_SCOPE),
        ("https://EXAMPLE.com/a", SkipReason.DUPLICATE),  # same URL once normalised
    }
    assert col.status is CollectionStatus.COMPLETE
    assert col.coverage is not None and col.coverage.obtained_units == 8
    assert len(raws) == 16
    assert {r.metadata["role"] for r in raws} == {"robots", "page"}


def test_crawl_max_depth(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    build_site(transport)
    col, _ = run(repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], max_depth=1)
    assert f"{SITE}/c" not in fetched(transport)
    assert (f"{SITE}/c", SkipReason.MAX_DEPTH) in skips(col)
    assert col.status is CollectionStatus.COMPLETE  # the depth limit is a policy boundary, not a gap


def test_crawl_max_pages_truncates(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    build_site(transport)
    col, _ = run(repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], max_pages=2)
    page_requests = [u for u in fetched(transport) if not u.endswith("/robots.txt")]
    assert page_requests == [f"{SITE}/", f"{SITE}/a"]
    assert col.status is CollectionStatus.PARTIAL
    assert col.coverage is not None
    assert col.coverage.truncated and col.coverage.truncation_reason == "max_pages"
    assert (f"{SITE}/b", SkipReason.MAX_PAGES) in skips(col)


def test_crawl_follows_redirects_within_limits(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/", status=301, headers=(("Location", "/home"),))
    transport.add(f"{SITE}/home", body=page("/out"), headers=HTML)
    transport.add(f"{SITE}/out", status=302, headers=(("Location", "https://other.example.org/"),))
    col, raws = run(repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    assert fetched(transport)[1:] == [f"{SITE}/", f"{SITE}/home", f"{SITE}/out"]
    assert ("https://other.example.org/", SkipReason.OUT_OF_SCOPE) in skips(col)
    redirect_env = envelopes(raws, repo)[1]
    assert redirect_env["status_code"] == 301 and redirect_env["location"] == "/home"

    loop = FakeTransport()
    loop.add(f"{SITE}/robots.txt", body=ALLOW_ALL, headers=TEXT)
    for i in range(5):
        loop.add(f"{SITE}/r{i}", status=301, headers=(("Location", f"/r{i + 1}"),))
    col2, _ = run(repo, loop, FakeClock(), project, CRAWL_PAGE_INVENTORY, [f"{SITE}/r0"], max_redirects=2)
    assert [u for u in fetched(loop) if not u.endswith("robots.txt")] == [f"{SITE}/r0", f"{SITE}/r1", f"{SITE}/r2"]
    assert col2.coverage is not None and any("max_redirects" in gap for gap in col2.coverage.known_gaps)


def test_body_limit_and_content_encoding(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    compressed = gzip.compress(page("/a"))
    transport.add(f"{SITE}/", body=compressed, headers=(*HTML, ("Content-Encoding", "gzip")))
    transport.add(f"{SITE}/a", body=b"x" * 5000, headers=TEXT)
    col, raws = run(repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], max_body_bytes=1000)
    assert f"{SITE}/a" in fetched(transport)  # links extracted from the decoded copy
    bodies = [r for r in raws if r.metadata["http_role"] == "body" and r.metadata["role"] == "page"]
    assert repo.read_raw_bytes(bodies[0]) == compressed  # stored as received, still compressed
    envs = [e for e in envelopes(raws, repo) if e["requested_url"] != f"{SITE}/robots.txt"]
    assert envs[0]["content_encoding"] == "gzip"
    assert envs[1]["truncated"] is True and envs[1]["body_size"] == 1000
    assert col.status is CollectionStatus.COMPLETE


# -- sitemaps and robots capabilities --------------------------------------------------------------


SITEMAP_INDEX = (
    b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    b"<sitemap><loc>https://example.com/pages.xml.gz</loc></sitemap></sitemapindex>"
)
URLSET = (
    b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    b"<url><loc>https://example.com/from-sitemap</loc></url></urlset>"
)


def test_sitemap_capability_follows_indexes_without_fetching_pages(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/sitemap.xml", body=SITEMAP_INDEX, headers=XML)
    transport.add(f"{SITE}/pages.xml.gz", body=gzip.compress(URLSET), headers=(("Content-Type", "application/gzip"),))
    col, raws = run(repo, transport, clock, project, CRAWL_SITEMAP, [f"{SITE}/sitemap.xml"])
    assert fetched(transport) == [f"{SITE}/robots.txt", f"{SITE}/sitemap.xml", f"{SITE}/pages.xml.gz"]
    assert {r.metadata["role"] for r in raws} == {"robots", "sitemap"}
    assert col.status is CollectionStatus.COMPLETE


def test_crawl_uses_sitemaps_inside_its_own_collection(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/sitemap.xml", body=URLSET, headers=XML)
    transport.add(f"{SITE}/", body=page(), headers=HTML)
    transport.add(f"{SITE}/from-sitemap", body=page(), headers=HTML)
    col, raws = run(
        repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"], sitemap_urls=[f"{SITE}/sitemap.xml"]
    )
    assert f"{SITE}/from-sitemap" in fetched(transport)
    assert {r.metadata["role"] for r in raws} == {"robots", "sitemap", "page"}
    assert {r.collection_id for r in raws} == {col.id}  # K-2: no dependency on other collections


def test_unparsable_sitemap_is_a_known_gap(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add(f"{SITE}/sitemap.xml", body=b"<html>oops", headers=XML)
    col, _ = run(repo, transport, clock, project, CRAWL_SITEMAP, [f"{SITE}/sitemap.xml"])
    assert col.coverage is not None and any("sitemap could not be parsed" in g for g in col.coverage.known_gaps)
    assert col.status is CollectionStatus.COMPLETE  # the response was obtained; its content is data


def test_robots_capability_fetches_each_origin_once(
    project: Project, repo: FilesystemRepository, transport: FakeTransport, clock: FakeClock
) -> None:
    transport.add("https://www.example.com/robots.txt", body=ALLOW_ALL, headers=TEXT)
    col, raws = run(
        repo,
        transport,
        clock,
        project,
        CRAWL_ROBOTS,
        [f"{SITE}/a", f"{SITE}/b", "https://www.example.com/", "https://other.example.org/"],
    )
    assert fetched(transport) == [f"{SITE}/robots.txt", "https://www.example.com/robots.txt"]
    assert skips(col) == {("https://other.example.org/", SkipReason.OUT_OF_SCOPE)}
    assert col.coverage is not None and col.coverage.expected_units == 2
    assert {r.metadata["role"] for r in raws} == {"robots"}


def test_everything_skipped_is_ok_empty(project: Project, repo: FilesystemRepository, clock: FakeClock) -> None:
    col, raws = run(repo, FakeTransport(), clock, project, HTTP_PAGE_FETCH, ["https://other.example.org/"])
    assert raws == []
    assert col.attempts[-1].outcome is AcquisitionOutcome.OK_EMPTY
    assert col.status is CollectionStatus.COMPLETE


# -- runner --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("outcome", "coverage", "expected"),
    [
        (AcquisitionOutcome.OK, CoverageReport(obtained_units=3), CollectionStatus.COMPLETE),
        (AcquisitionOutcome.OK_EMPTY, CoverageReport(), CollectionStatus.COMPLETE),
        (
            AcquisitionOutcome.OK,
            CoverageReport(obtained_units=3, truncated=True, truncation_reason="max_pages"),
            CollectionStatus.PARTIAL,
        ),
        (
            AcquisitionOutcome.OK,
            CoverageReport(obtained_units=1, failed_units=[FailedUnit(unit="u", outcome=AcquisitionOutcome.TIMEOUT)]),
            CollectionStatus.PARTIAL,
        ),
        (AcquisitionOutcome.TIMEOUT, CoverageReport(obtained_units=2), CollectionStatus.PARTIAL),
        (AcquisitionOutcome.SOURCE_UNAVAILABLE, CoverageReport(), CollectionStatus.FAILED),
    ],
)
def test_terminal_status(outcome: AcquisitionOutcome, coverage: CoverageReport, expected: CollectionStatus) -> None:
    assert terminal_status(AcquisitionReport(outcome=outcome, coverage=coverage)) is expected


def test_runner_rejects_wrong_project_or_state(project: Project, repo: FilesystemRepository) -> None:
    runner = AcquisitionRunner(repo, producer_id="p", producer_version="1")

    class NoopTask:
        def acquire(self, project: Project, collection: Collection, sink: RawSink) -> AcquisitionReport:
            return AcquisitionReport(outcome=AcquisitionOutcome.OK_EMPTY, coverage=CoverageReport())

    col = crawler(repo, FakeTransport(), FakeClock()).new_collection(project, HTTP_PAGE_FETCH, [f"{SITE}/"])
    other = project.model_copy(update={"id": "prj_other"})
    with pytest.raises(ValueError, match="belongs to project"):
        runner.run(other, col, NoopTask(), clock_now=T0)
    done, raws = runner.run(project, col, NoopTask(), clock_now=T0)
    assert done.status is CollectionStatus.COMPLETE and raws == []
    with pytest.raises(ValueError, match="expected 'requested'"):
        runner.run(project, done, NoopTask(), clock_now=T0)


def test_runner_leaves_collection_acquiring_on_unexpected_error(project: Project, repo: FilesystemRepository) -> None:
    runner = AcquisitionRunner(repo, producer_id="p", producer_version="1")

    class BrokenTask:
        def acquire(self, project: Project, collection: Collection, sink: RawSink) -> AcquisitionReport:
            raise RuntimeError("bug")

    col = crawler(repo, FakeTransport(), FakeClock()).new_collection(project, HTTP_PAGE_FETCH, [f"{SITE}/"])
    with pytest.raises(RuntimeError, match="bug"):
        runner.run(project, col, BrokenTask(), clock_now=T0)
    assert repo.get(Collection, col.id).status is CollectionStatus.ACQUIRING


# -- coverage model --------------------------------------------------------------------------------------


def test_coverage_model_rules() -> None:
    with pytest.raises(ValidationError, match="truncation_reason is required"):
        CoverageReport(truncated=True)
    with pytest.raises(ValidationError, match="only allowed when truncated"):
        CoverageReport(truncation_reason="x")
    with pytest.raises(ValidationError, match="successful outcome"):
        FailedUnit(unit="u", outcome=AcquisitionOutcome.OK)
    assert {r.value for r in SkipReason} == {"robots_disallowed", "out_of_scope", "max_pages", "max_depth", "duplicate"}
    assert SkippedUnit(unit="u", reason=SkipReason.DUPLICATE).reason is SkipReason.DUPLICATE
    assert not ({r.value for r in SkipReason} & {o.value for o in AcquisitionOutcome})  # skip ≠ failure


def test_complete_collection_cannot_hide_gaps(project: Project, repo: FilesystemRepository) -> None:
    col = crawler(repo, FakeTransport(), FakeClock()).new_collection(project, HTTP_PAGE_FETCH, [f"{SITE}/"])
    started = col.start(at=T0).record_attempt(AcquisitionOutcome.OK, at=T0)
    truncated = started.set_coverage(CoverageReport(obtained_units=1, truncated=True, truncation_reason="max_pages"))
    with pytest.raises(ValidationError, match="use 'partial'"):
        truncated.finish(CollectionStatus.COMPLETE, at=T0)
    assert truncated.finish(CollectionStatus.PARTIAL, at=T0).status is CollectionStatus.PARTIAL


# -- stdlib transport (fake http.client connection, no socket) ---------------------------------------------


class FakeResponse:
    def __init__(self, status: int, body: bytes, headers: list[tuple[str, str]], version: int = 11) -> None:
        self.status = status
        self.reason = http.client.responses.get(status, "")
        self.version = version
        self._headers = headers
        self._body = body

    def getheaders(self) -> list[tuple[str, str]]:
        return self._headers

    def read(self, amt: int | None = None) -> bytes:
        return self._body if amt is None else self._body[:amt]


class FakeConnection:
    def __init__(self, response: FakeResponse | None = None, error: BaseException | None = None) -> None:
        self.response = response
        self.error = error
        self.sent: list[tuple[str, str, dict[str, str]]] = []
        self.closed = False

    def request(self, method: str, url: str, body: None = None, headers: Mapping[str, str] | None = None) -> None:
        self.sent.append((method, url, dict(headers or {})))
        if self.error is not None:
            raise self.error

    def getresponse(self) -> Any:
        return self.response

    def close(self) -> None:
        self.closed = True


def stdlib_transport(
    connection: FakeConnection,
) -> tuple[StdlibHttpTransport, list[tuple[str, str, int | None, float]]]:
    calls: list[tuple[str, str, int | None, float]] = []

    def factory(scheme: str, host: str, port: int | None, timeout: float) -> Any:
        calls.append((scheme, host, port, timeout))
        return connection

    return StdlibHttpTransport(connection_factory=factory), calls


def request(url: str = "https://example.com:8443/a?b=1", max_body: int = 100) -> HttpRequest:
    return HttpRequest(url=url, user_agent=DEFAULT_USER_AGENT, timeout_seconds=10.0, max_body_bytes=max_body)


def test_stdlib_transport_returns_any_status_without_following_redirects() -> None:
    conn = FakeConnection(FakeResponse(301, b"", [("Location", "/b"), ("Set-Cookie", "a"), ("Set-Cookie", "b")]))
    transport, calls = stdlib_transport(conn)
    response = transport.send(request())
    assert calls == [("https", "example.com", 8443, 10.0)]
    method, target, headers = conn.sent[0]
    assert (method, target) == ("GET", "/a?b=1")
    assert headers["User-Agent"] == DEFAULT_USER_AGENT and headers["Accept-Encoding"] == "identity"
    assert response.status_code == 301 and response.http_version == "HTTP/1.1"
    assert response.header("location") == "/b"
    assert response.headers == (("Location", "/b"), ("Set-Cookie", "a"), ("Set-Cookie", "b"))
    assert conn.closed


def test_stdlib_transport_truncates_the_body() -> None:
    transport, _ = stdlib_transport(FakeConnection(FakeResponse(200, b"x" * 150, [], version=10)))
    response = transport.send(request(max_body=100))
    assert response.body == b"x" * 100 and response.body_truncated
    assert response.http_version == "HTTP/1.0"


@pytest.mark.parametrize(
    ("error", "outcome", "prefix"),
    [
        (TimeoutError("timed out"), AcquisitionOutcome.TIMEOUT, "timeout"),
        (socket.gaierror(-2, "Name or service not known"), AcquisitionOutcome.SOURCE_UNAVAILABLE, "dns"),
        (ssl.SSLError("certificate verify failed"), AcquisitionOutcome.SOURCE_UNAVAILABLE, "tls"),
        (ConnectionRefusedError("refused"), AcquisitionOutcome.SOURCE_UNAVAILABLE, "connection"),
        (http.client.BadStatusLine("garbage"), AcquisitionOutcome.MALFORMED_RESPONSE, "http"),
    ],
)
def test_stdlib_transport_maps_transport_failures(
    error: BaseException, outcome: AcquisitionOutcome, prefix: str
) -> None:
    conn = FakeConnection(error=error)
    transport, _ = stdlib_transport(conn)
    with pytest.raises(TransportError) as info:
        transport.send(request())
    assert info.value.outcome is outcome and info.value.message.startswith(prefix)
    assert conn.closed


def test_stdlib_transport_rejects_relative_urls() -> None:
    transport, _ = stdlib_transport(FakeConnection())
    with pytest.raises(ValueError, match="absolute"):
        transport.send(request(url="/relative"))


@pytest.mark.parametrize("model", [CoverageReport, FailedUnit, SkippedUnit, Collection])
def test_exported_schemas_match_models(model: type[CoverageReport | FailedUnit | SkippedUnit | Collection]) -> None:
    path = Path(__file__).resolve().parents[1] / "docs" / "schemas" / f"{model.__name__}.schema.json"
    assert json.loads(path.read_text(encoding="utf-8")) == model.model_json_schema()
    if model is Collection:
        assert "coverage" in model.model_json_schema()["properties"]


def test_crawler_obeys_rfc9309_literal_special_characters(
    project: Project, repo: FilesystemRepository, clock: FakeClock
) -> None:
    """End to end: the three divergences fixed in ADR-035 (decision 7) are never fetched."""
    transport = FakeTransport()
    transport.add(
        f"{SITE}/robots.txt",
        body=b"User-agent: *\nDisallow: /path/file-with-a-%2A.html\nDisallow: /path/foo-%24\n"
        b"Disallow: /foo/bar?baz=https://foo.bar\n",
        headers=TEXT,
    )
    transport.add(
        f"{SITE}/",
        body=page("/path/file-with-a-*.html", "/path/foo-$", "/foo/bar?baz=https%3A%2F%2Ffoo.bar", "/path/other.html"),
        headers=HTML,
    )
    transport.add(f"{SITE}/path/other.html", body=page(), headers=HTML)
    col, _ = run(repo, transport, clock, project, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    assert fetched(transport) == [f"{SITE}/robots.txt", f"{SITE}/", f"{SITE}/path/other.html"]
    assert skips(col) == {
        (f"{SITE}/path/file-with-a-*.html", SkipReason.ROBOTS_DISALLOWED),
        (f"{SITE}/path/foo-$", SkipReason.ROBOTS_DISALLOWED),
        (f"{SITE}/foo/bar?baz=https%3A%2F%2Ffoo.bar", SkipReason.ROBOTS_DISALLOWED),
    }
