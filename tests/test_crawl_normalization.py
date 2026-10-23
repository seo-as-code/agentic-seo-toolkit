"""1B.3a: normalized crawl model + native normalizer (ADR-036, ADR-037).

Synthetic site on example.com served by ``FakeTransport`` (no network, T-17). Each test crawls it
with the native crawler (1B.2) and normalizes the resulting RAW.
"""

from __future__ import annotations

import gzip
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from agentic_seo.collectors.http_transport import FakeTransport
from agentic_seo.collectors.native_crawler import (
    CRAWL_PAGE_INVENTORY,
    HTTP_PAGE_FETCH,
    SOURCE_ID,
    NativeCrawler,
)
from agentic_seo.models import (
    ENTITY_MODELS,
    Collection,
    CrawlResource,
    FieldUnavailability,
    HtmlDocument,
    HttpResponseFacts,
    Project,
    RawArtifact,
    semantically_equal,
)
from agentic_seo.models.crawl import (
    DOCUMENT_UNAVAILABLE_FIELDS,
    NOT_SUPPORTED,
    document_id_for,
    not_available,
    resource_id_for,
)
from agentic_seo.models.enums import (
    AcquisitionOutcome,
    CrawlRole,
    DocumentStatus,
    ProducerType,
    SkipReason,
    Unavailability,
    UnavailableReason,
)
from agentic_seo.normalizers.http_exchange import (
    NORMALIZER_ID,
    NORMALIZER_VERSION,
    ExchangeIntegrityError,
    HttpExchange,
    HttpExchangeNormalizer,
    normalize_collection,
    resolve_exchanges,
)
from agentic_seo.storage.filesystem import FilesystemRepository, IdempotencyConflictError
from agentic_seo.web.content import decode_content_encoding
from agentic_seo.web.links import extract_links
from agentic_seo.web.urls import normalize_url

T0 = datetime(2026, 9, 30, 8, 0, tzinfo=UTC)
SITE = "https://example.com"
HTML = (("Content-Type", "text/html; charset=utf-8"),)
TEXT = (("Content-Type", "text/plain"),)
ROBOTS = b"User-agent: *\nDisallow: /private\n"
SCHEMAS = Path(__file__).resolve().parents[1] / "docs" / "schemas"


class FakeClock:
    def __init__(self) -> None:
        self.elapsed = 0.0

    def now(self) -> datetime:
        return T0 + timedelta(seconds=self.elapsed)

    def monotonic(self) -> float:
        return self.elapsed

    def sleep(self, seconds: float) -> None:
        self.elapsed += max(seconds, 0.0)


def html(title: str, *links: str, head: str = "") -> bytes:
    anchors = "".join(f'<a href="{href}">{href}</a>' for href in links)
    head_html = f"<head><title>{title}</title>{head}</head>"
    return f"<html lang='en'>{head_html}<body><h1>{title}</h1>{anchors}</body></html>".encode()


@pytest.fixture
def project() -> Project:
    return Project(id="prj_crawl", name="Synthetic", domain="example.com", confidentiality="anonymized")


@pytest.fixture
def repo(tmp_path: Path) -> FilesystemRepository:
    return FilesystemRepository(tmp_path / "data", "prj_crawl")


def crawl(
    repo: FilesystemRepository,
    project: Project,
    transport: FakeTransport,
    capability: str,
    urls: list[str],
    **policy: Any,
) -> Collection:
    crawler = NativeCrawler(repo, transport, FakeClock())
    done, _ = crawler.acquire(project, crawler.new_collection(project, capability, urls, **policy))
    return done


def site() -> FakeTransport:
    t = FakeTransport()
    t.add(f"{SITE}/robots.txt", body=ROBOTS, headers=TEXT)
    t.add(
        f"{SITE}/",
        body=html("Home", "/a", "/private/x", "https://other.example.org/", "/moved", "/gone", "/boom", "/doc.pdf"),
        headers=(*HTML, ("X-Robots-Tag", "googlebot: noarchive"), ("Link", '<https://example.com/>; rel="canonical"')),
    )
    t.add(f"{SITE}/a", body=html("A page", "/", head='<link rel="canonical" href="/a?ref=canon">'), headers=HTML)
    t.add(f"{SITE}/moved", status=301, body=b"<html><title>Moved</title></html>", headers=(*HTML, ("Location", "/a")))
    t.add(f"{SITE}/gone", status=404, body=html("Not found", "/"), headers=HTML)
    t.add(f"{SITE}/boom", status=500, body=html("Server error"), headers=HTML)
    t.add(f"{SITE}/doc.pdf", body=b"%PDF-1.4", headers=(("Content-Type", "application/pdf"),))
    return t


def by_url(objects: list[CrawlResource | HtmlDocument]) -> dict[str, CrawlResource]:
    return {o.url: o for o in objects if isinstance(o, CrawlResource)}


def documents(objects: list[CrawlResource | HtmlDocument]) -> dict[str, HtmlDocument]:
    return {o.resource_id: o for o in objects if isinstance(o, HtmlDocument)}


@pytest.fixture
def crawled(repo: FilesystemRepository, project: Project) -> tuple[Collection, list[CrawlResource | HtmlDocument]]:
    col = crawl(repo, project, site(), CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    return col, normalize_collection(repo, col.id)


# -- I-4: HTTP status is independent of document existence ----------------------------------------


@pytest.mark.parametrize(
    ("path", "status", "document_status", "title"),
    [
        ("/", 200, DocumentStatus.EXTRACTED, "Home"),
        ("/moved", 301, DocumentStatus.EXTRACTED, "Moved"),
        ("/gone", 404, DocumentStatus.EXTRACTED, "Not found"),
        ("/boom", 500, DocumentStatus.EXTRACTED, "Server error"),
        ("/doc.pdf", 200, DocumentStatus.NOT_HTML, None),
        ("/robots.txt", 200, DocumentStatus.NOT_HTML, None),
    ],
)
def test_status_is_independent_of_document_existence(
    crawled: tuple[Collection, list[CrawlResource | HtmlDocument]],
    path: str,
    status: int,
    document_status: DocumentStatus,
    title: str | None,
) -> None:
    _, objects = crawled
    resource = by_url(objects)[f"{SITE}{path}"]
    assert resource.response is not None and resource.response.status_code == status
    assert resource.document_status is document_status
    doc = documents(objects).get(resource.id)
    assert (doc is not None) is (title is not None)
    if doc is not None:
        assert doc.titles == [title]
        assert doc.id == document_id_for(resource.id)


@pytest.mark.parametrize(
    ("status", "body", "headers", "expected"),
    [
        (410, b"<html><title>Gone</title></html>", HTML, DocumentStatus.EXTRACTED),
        (
            302,
            b"",
            (
                *HTML,
                ("Location", "/"),
            ),
            DocumentStatus.NO_BODY,
        ),
        (200, b"<html><title>x</title></html>", (), DocumentStatus.MEDIA_TYPE_UNDECLARED),  # no sniffing
        (200, b"<html><title>x</title></html>", TEXT, DocumentStatus.NOT_HTML),  # declared type wins
        (200, gzip.compress(b"<title>zip</title>"), (*HTML, ("Content-Encoding", "gzip")), DocumentStatus.EXTRACTED),
        (200, b"not gzip at all", (*HTML, ("Content-Encoding", "gzip")), DocumentStatus.UNDECODABLE),
        (200, b"<html></html>", (("Content-Type", "application/xhtml+xml"),), DocumentStatus.EXTRACTED),
    ],
)
def test_representation_gated_document(
    repo: FilesystemRepository,
    project: Project,
    status: int,
    body: bytes,
    headers: tuple[tuple[str, str], ...],
    expected: DocumentStatus,
) -> None:
    t = FakeTransport()
    t.add(f"{SITE}/robots.txt", body=b"", headers=TEXT)
    t.add(f"{SITE}/x", status=status, body=body, headers=headers)
    col = crawl(repo, project, t, HTTP_PAGE_FETCH, [f"{SITE}/x"])
    objects = normalize_collection(repo, col.id)
    resource = by_url(objects)[f"{SITE}/x"]
    assert resource.document_status is expected
    assert (resource.id in documents(objects)) is (expected is DocumentStatus.EXTRACTED)
    if expected is DocumentStatus.EXTRACTED and resource.response and resource.response.content_encoding:
        assert documents(objects)[resource.id].titles == ["zip"]


# -- URL terminology: normalized URL ≠ canonical URL -------------------------------------------------


def test_normalized_url_and_canonical_url_are_distinct(
    crawled: tuple[Collection, list[CrawlResource | HtmlDocument]],
) -> None:
    _, objects = crawled
    resource = by_url(objects)[f"{SITE}/a"]
    doc = documents(objects)[resource.id]
    assert resource.url == f"{SITE}/a" == normalize_url(resource.url_raw)
    assert [(c.raw, c.url) for c in doc.canonicals] == [("/a?ref=canon", f"{SITE}/a?ref=canon")]
    home = by_url(objects)[f"{SITE}/"]
    assert home.response is not None
    assert [(e.rel, e.target.url) for e in home.response.link_header] == [(["canonical"], f"{SITE}/")]
    for model in (CrawlResource, HtmlDocument, HttpResponseFacts):
        url_fields = [name for name in model.model_fields if "canonical" in name]
        assert url_fields in ([], ["canonicals"])  # "canonical" only names the rel=canonical signal


# -- unavailable semantics (D-1e) -----------------------------------------------------------------------


def test_native_unavailable_declarations(crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]) -> None:
    _, objects = crawled
    home = by_url(objects)[f"{SITE}/"]
    a_page = by_url(objects)[f"{SITE}/a"]
    assert home.unavailable == {"discovery_depth": NOT_SUPPORTED}  # not recorded in native RAW
    assert home.discovery_depth is None
    assert home.response is not None and a_page.response is not None
    assert [(d.bot, d.directives) for d in home.response.x_robots_tag] == [("googlebot", ["noarchive"])]
    assert a_page.response.x_robots_tag == [] and "response.x_robots_tag" not in a_page.unavailable  # observed absent
    doc = documents(objects)[a_page.id]
    assert doc.unavailable == {} and doc.meta_descriptions == []  # authoritative: there is no description


def test_truncated_body_makes_document_fields_lower_bounds(repo: FilesystemRepository, project: Project) -> None:
    t = FakeTransport()
    t.add(f"{SITE}/robots.txt", body=b"", headers=TEXT)
    long_page = b"<html lang='en'><head><title>Kept</title></head><body>" + b"x" * 500 + b"<h1>Lost</h1></body></html>"
    t.add(f"{SITE}/big", body=long_page, headers=HTML)
    col = crawl(repo, project, t, HTTP_PAGE_FETCH, [f"{SITE}/big"], max_body_bytes=200)
    objects = normalize_collection(repo, col.id)
    resource = by_url(objects)[f"{SITE}/big"]
    assert resource.response is not None and resource.response.body_truncated is True
    doc = documents(objects)[resource.id]
    assert doc.titles == ["Kept"] and doc.headings == []  # headings beyond the cut are unknown, not absent
    lists = DOCUMENT_UNAVAILABLE_FIELDS - {"html_lang", "base_href", "meta_refresh"}
    for name in lists:
        assert doc.unavailable[name] == not_available(UnavailableReason.BODY_TRUNCATED)
    assert doc.html_lang == "en" and "html_lang" not in doc.unavailable  # found first occurrence: authoritative
    assert doc.base_href is None and doc.unavailable["base_href"].availability is Unavailability.NOT_AVAILABLE


def test_unavailable_contract_is_validated() -> None:
    with pytest.raises(ValidationError, match="requires a reason"):
        FieldUnavailability(availability=Unavailability.NOT_AVAILABLE)
    with pytest.raises(ValidationError, match="has no reason"):
        FieldUnavailability(availability=Unavailability.NOT_SUPPORTED, reason=UnavailableReason.BODY_TRUNCATED)
    # ADR-039 / SPEC-PIPE-001 C8: mapping_unverified is a level without a reason
    with pytest.raises(ValidationError, match="mapping_unverified field has no reason"):
        FieldUnavailability(availability=Unavailability.MAPPING_UNVERIFIED, reason=UnavailableReason.BODY_TRUNCATED)
    assert FieldUnavailability(availability=Unavailability.MAPPING_UNVERIFIED).reason is None


def test_unavailability_levels_are_the_three_of_adr_039() -> None:
    assert [u.value for u in Unavailability] == ["not_supported", "not_available", "mapping_unverified"]
    assert "not ``DataAvailability``" in (Unavailability.__doc__ or "")


def test_unavailable_values_must_be_consistent(crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]) -> None:
    _, objects = crawled
    doc = next(iter(documents(objects).values()))
    data = doc.model_dump()
    with pytest.raises(ValidationError, match="not_supported but has a value"):
        HtmlDocument.model_validate({**data, "unavailable": {"titles": NOT_SUPPORTED.model_dump()}})
    with pytest.raises(ValidationError, match="a scalar must be None"):
        HtmlDocument.model_validate(
            {**data, "unavailable": {"html_lang": not_available(UnavailableReason.BODY_TRUNCATED).model_dump()}}
        )
    with pytest.raises(ValidationError, match="cannot be declared unavailable"):
        HtmlDocument.model_validate({**data, "unavailable": {"word_count": NOT_SUPPORTED.model_dump()}})


def test_mapping_unverified_field_must_be_empty(crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]) -> None:
    """The owning model enforces the empty value (C8): None for scalars, [] for lists; a value is an error."""
    _, objects = crawled
    unverified = FieldUnavailability(availability=Unavailability.MAPPING_UNVERIFIED).model_dump()
    doc = next(d for d in documents(objects).values() if d.titles and d.html_lang)
    data = doc.model_dump()
    with pytest.raises(ValidationError, match="mapping_unverified but has a value"):
        HtmlDocument.model_validate({**data, "unavailable": {"titles": unverified}})
    with pytest.raises(ValidationError, match="mapping_unverified but has a value"):
        HtmlDocument.model_validate({**data, "unavailable": {"html_lang": unverified}})
    emptied = HtmlDocument.model_validate(
        {**data, "titles": [], "html_lang": None, "unavailable": {"titles": unverified, "html_lang": unverified}}
    )
    assert emptied.unavailable["titles"].availability is Unavailability.MAPPING_UNVERIFIED


# -- determinism and idempotency (I-12, ADR-037) -----------------------------------------------------------


def test_normalizing_twice_gives_same_identity_payload_and_lineage(
    repo: FilesystemRepository, crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]
) -> None:
    col, first = crawled
    later = HttpExchangeNormalizer(repo, now=lambda: T0 + timedelta(days=7))
    second = [obj for exchange in resolve_exchanges(repo, col.id) for obj in later.normalize_exchange(exchange)]
    assert [o.id for o in first] == [o.id for o in second]  # same identity
    for a, b in zip(first, second, strict=True):
        assert a != b  # executed_at differs...
        assert semantically_equal(a, b)  # ...and nothing else: same payload and provenance lineage
        steps_a = [
            (s.step_id, s.producer_id, s.producer_version, s.input_ids, s.parameters) for s in a.provenance.steps
        ]
        steps_b = [
            (s.step_id, s.producer_id, s.producer_version, s.input_ids, s.parameters) for s in b.provenance.steps
        ]
        assert steps_a == steps_b
        assert a.provenance.steps[-1].executed_at != b.provenance.steps[-1].executed_at
    for obj in second:
        assert repo.put_idempotent(obj) == obj.id  # second persistence: no-op, no conflict
    for obj in first:
        assert repo.revisions(type(obj), obj.id) == 1


def test_repeated_collection_normalization_is_a_no_op(
    repo: FilesystemRepository, crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]
) -> None:
    col, first = crawled
    again = normalize_collection(repo, col.id, HttpExchangeNormalizer(repo, now=lambda: T0 + timedelta(hours=1)))
    assert [o.id for o in again] == [o.id for o in first]
    assert len(list(repo.iter_latest(CrawlResource))) == len(by_url(first))
    tampered = documents(first)[by_url(first)[f"{SITE}/"].id].model_copy(update={"titles": ["Tampered"]})
    with pytest.raises(IdempotencyConflictError):
        repo.put_idempotent(tampered)


def test_identity_is_derived_from_declared_inputs(
    crawled: tuple[Collection, list[CrawlResource | HtmlDocument]],
) -> None:
    _, objects = crawled
    for resource in by_url(objects).values():
        assert resource.id == resource_id_for(NORMALIZER_ID, NORMALIZER_VERSION, resource.raw_artifact_id, "")
        step = resource.provenance.steps[-1]
        assert step.producer_type is ProducerType.NORMALIZER
        assert step.parameters == {"locator": "", "decode_limit_bytes": 50 * 1024 * 1024}


# -- provenance (I-3) ----------------------------------------------------------------------------------------


def test_provenance_is_acquisition_lineage(
    repo: FilesystemRepository, crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]
) -> None:
    col, objects = crawled
    for obj in objects:
        prov = obj.provenance
        assert prov.run_id is None
        assert prov.collection_ids == [col.id] and prov.source_ids == [SOURCE_ID]
        envelope, body = (repo.get(RawArtifact, rid) for rid in prov.raw_artifact_ids)
        assert envelope.id == obj.raw_artifact_id and envelope.metadata["http_role"] == "envelope"
        assert body.metadata["http_role"] == "body"
        assert {envelope.collection_id, body.collection_id} == {col.id}
        assert [s.producer_type for s in prov.steps] == [
            ProducerType.COLLECTOR,
            ProducerType.COLLECTOR,
            ProducerType.NORMALIZER,
        ]
        assert prov.steps[-1].input_ids == [envelope.id, body.id]
    with pytest.raises(ValidationError, match="run_id"):
        resource = next(iter(by_url(objects).values()))
        CrawlResource.model_validate(
            {**resource.model_dump(), "provenance": {**resource.provenance.model_dump(), "run_id": "run_x"}}
        )


# -- RAW re-derivability (I-10) ---------------------------------------------------------------------------------


def test_links_are_rederivable_from_raw_for_any_status(
    repo: FilesystemRepository, crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]
) -> None:
    col, objects = crawled
    for exchange in resolve_exchanges(repo, col.id):
        resource = next(r for r in by_url(objects).values() if r.raw_artifact_id == exchange.envelope.id)
        doc = documents(objects).get(resource.id)
        if doc is None:
            continue
        assert resource.response is not None
        body = decode_content_encoding(repo.read_raw_bytes(exchange.body), resource.response.content_encoding, 10**7)
        base, links = extract_links(body.decode("utf-8"))
        assert base is None
        assert [(link.href_raw, link.tag, tuple(link.rel)) for link in doc.links] == [
            (x.href, x.tag, x.rel) for x in links
        ]
        assert [link.url for link in doc.links] == [normalize_url(x.href, resource.url) for x in links]
    gone = documents(objects)[by_url(objects)[f"{SITE}/gone"].id]
    assert [link.url for link in gone.links] == [f"{SITE}/"]  # a 404 document keeps its links


def test_2xx_links_are_the_frontier_candidates(crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]) -> None:
    col, objects = crawled
    candidates = {
        link.url
        for resource in by_url(objects).values()
        if resource.response and 200 <= resource.response.status_code < 300
        for link in (documents(objects)[resource.id].links if resource.id in documents(objects) else [])
        if link.url
    }
    fetched_pages = {url for url, r in by_url(objects).items() if r.role is CrawlRole.PAGE} - {f"{SITE}/"}
    assert fetched_pages <= candidates  # every page the crawler reached came from a 2xx document link
    assert col.coverage is not None
    skipped = {s.unit for s in col.coverage.skipped_units if s.reason is not SkipReason.DUPLICATE}
    assert skipped <= candidates  # and so did every policy skip


# -- coverage boundary (I-6) ---------------------------------------------------------------------------------------


def test_skipped_and_failed_urls_produce_no_normalized_objects(repo: FilesystemRepository, project: Project) -> None:
    t = site()
    t.fail(f"{SITE}/a", AcquisitionOutcome.TIMEOUT, "timed out")
    col = crawl(repo, project, t, CRAWL_PAGE_INVENTORY, [f"{SITE}/"])
    objects = normalize_collection(repo, col.id)
    assert col.coverage is not None
    missing = {u.unit for u in col.coverage.failed_units} | {u.unit for u in col.coverage.skipped_units}
    assert {f"{SITE}/a", f"{SITE}/private/x", "https://other.example.org/"} <= missing
    assert not missing & set(by_url(objects))
    envelopes = [r for r in repo.raw_artifacts_of(col.id) if r.metadata["http_role"] == "envelope"]
    assert len(by_url(objects)) == len(envelopes)  # one resource per obtained response, nothing else
    assert all(r.response is not None and r.no_response is None for r in by_url(objects).values())


# -- exchange resolution (I-13) ------------------------------------------------------------------------------------


def test_identical_bodies_of_two_urls_pair_correctly(repo: FilesystemRepository, project: Project) -> None:
    t = FakeTransport()
    t.add(f"{SITE}/robots.txt", body=b"", headers=TEXT)
    for name in ("x", "y"):
        t.add(f"{SITE}/{name}", status=404, body=b"<html><title>404</title></html>", headers=HTML)
    col = crawl(repo, project, t, HTTP_PAGE_FETCH, [f"{SITE}/x", f"{SITE}/y"])
    exchanges = resolve_exchanges(repo, col.id)
    assert len(exchanges) == 3
    for exchange in exchanges:
        assert exchange.envelope.metadata["url"] == exchange.body.metadata["url"]
    x = next(e for e in exchanges if e.envelope.metadata["url"] == f"{SITE}/x")
    y = next(e for e in exchanges if e.envelope.metadata["url"] == f"{SITE}/y")
    assert x.body.raw_hash == y.body.raw_hash and x.body.id != y.body.id


class _Reader:
    def __init__(self, repo: FilesystemRepository, artifacts: list[RawArtifact]) -> None:
        self.repo = repo
        self.artifacts = artifacts

    def raw_artifacts_of(self, collection_id: str) -> list[RawArtifact]:
        return self.artifacts

    def read_raw_bytes(self, artifact: RawArtifact) -> bytes:
        return self.repo.read_raw_bytes(artifact)


def test_resolver_never_guesses(repo: FilesystemRepository, project: Project) -> None:
    t = FakeTransport()
    t.add(f"{SITE}/robots.txt", body=b"", headers=TEXT)
    t.add(f"{SITE}/x", body=b"<html></html>", headers=HTML)
    col = crawl(repo, project, t, HTTP_PAGE_FETCH, [f"{SITE}/x"])
    raws = repo.raw_artifacts_of(col.id)
    envelopes = [r for r in raws if r.metadata["http_role"] == "envelope"]
    bodies = [r for r in raws if r.metadata["http_role"] == "body"]
    with pytest.raises(ExchangeIntegrityError, match="expected exactly one body"):
        resolve_exchanges(_Reader(repo, envelopes + bodies[:1]), col.id)
    with pytest.raises(ExchangeIntegrityError, match="bodies without an envelope"):
        resolve_exchanges(_Reader(repo, envelopes[:1] + bodies), col.id)
    stray = bodies[0].model_copy(update={"metadata": {**bodies[0].metadata, "http_role": "other"}})
    with pytest.raises(ExchangeIntegrityError, match="unknown http_role"):
        resolve_exchanges(_Reader(repo, [*raws, stray]), col.id)
    mismatched = HttpExchange(envelope=envelopes[0], body=bodies[1])
    with pytest.raises(ExchangeIntegrityError, match="does not describe body"):
        HttpExchangeNormalizer(repo).normalize_exchange(mismatched)


# -- model rules and no analysis in NORMALIZED (I-8) -------------------------------------------------------------------

FORBIDDEN_FIELDS = {
    "indexable",
    "indexability",
    "indexability_reason",
    "internal_links_in",
    "internal_links_out",
    "inlinks",
    "outlinks",
    "word_count",
    "content_hash",
    "link_score",
    "duplicate",
    "broken",
    "performance_metric_ids",
    "entity_ids",
    "run_id",
}


def _all_property_names(schema: dict[str, Any]) -> set[str]:
    names = set(schema.get("properties", {}))
    for sub in schema.get("$defs", {}).values():
        names |= set(sub.get("properties", {}))
    return names


@pytest.mark.parametrize("model", [CrawlResource, HtmlDocument])
def test_no_analysis_fields_in_normalized_models(model: type[CrawlResource | HtmlDocument]) -> None:
    names = _all_property_names(model.model_json_schema())
    assert not names & FORBIDDEN_FIELDS - {"run_id"}
    assert "run_id" in names  # only inside provenance, where the model requires it to be None
    assert "LinkEdge" not in {m.__name__ for m in ENTITY_MODELS} and "Page" not in {m.__name__ for m in ENTITY_MODELS}


def test_resource_without_response_rules(crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]) -> None:
    _, objects = crawled
    data = next(iter(by_url(objects).values())).model_dump()
    no_response = {**data, "response": None, "no_response": "source reported a timeout", "document_status": "no_body"}
    assert CrawlResource.model_validate(no_response).response is None  # allowed when a source reports it
    with pytest.raises(ValidationError, match="if and only if"):
        CrawlResource.model_validate({**data, "response": None})
    with pytest.raises(ValidationError, match="cannot have an HTML representation"):
        CrawlResource.model_validate({**no_response, "document_status": "extracted"})
    with pytest.raises(ValidationError, match="depth_semantics"):
        CrawlResource.model_validate({**data, "discovery_depth": 1, "unavailable": {}})


def test_document_identity_and_link_order_rules(crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]) -> None:
    _, objects = crawled
    data = next(iter(documents(objects).values())).model_dump()
    with pytest.raises(ValidationError, match="document_id_for"):
        HtmlDocument.model_validate({**data, "id": "doc_other"})
    if data["links"]:
        swapped = [{**link, "ordinal": i + 1} for i, link in enumerate(data["links"])]
        with pytest.raises(ValidationError, match="ordinals"):
            HtmlDocument.model_validate({**data, "links": swapped})


def test_round_trip_and_schemas(
    repo: FilesystemRepository, crawled: tuple[Collection, list[CrawlResource | HtmlDocument]]
) -> None:
    _, objects = crawled
    for obj in objects:
        assert repo.get(type(obj), obj.id) == obj
        assert type(obj).model_validate_json(obj.model_dump_json()) == obj
    for model in (CrawlResource, HtmlDocument, HttpResponseFacts, FieldUnavailability):
        path = SCHEMAS / f"{model.__name__}.schema.json"
        assert json.loads(path.read_text(encoding="utf-8")) == model.model_json_schema()
    assert not (SCHEMAS / "Page.schema.json").exists()
