"""Crawl-specific normalization boundary for native HTTP exchanges (ADR-036 D-1d, 1B.3a).

The generic ``protocols.Normalizer`` (one raw in) is unchanged. A native exchange is **two**
raws (ADR-035 N-1), so it goes through its own boundary::

    Collection raws ──resolve_exchanges──► HttpExchange(envelope, body)
                    ──HttpExchangeNormalizer.normalize_exchange──► CrawlResource [+ HtmlDocument]
                    ──normalize_collection──► put_idempotent (ADR-037)

Pairing (I-13): inside one collection, the envelope and the body share ``metadata.url``,
``metadata.role`` and ``body_sha256 == body.raw_hash``. A missing, extra or ambiguous raw is an
``ExchangeIntegrityError``; the resolver never guesses. Raw bytes are read only through
``read_raw_bytes`` (hash, size and location verified).

Determinism (I-12): ids and the normalizer ``TransformationStep.step_id`` are derived from the
normalizer id and version, the anchor raw (the envelope) and the locator (``""``: one exchange
per envelope). Step parameters are constants. Only ``executed_at`` varies between runs; it is
execution metadata and ignored by ``semantically_equal``. Nothing else (time, randomness,
environment, external state, unordered iteration) may influence the output.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from agentic_seo.collectors.native_crawler import ENVELOPE_VERSION, SOURCE_ID
from agentic_seo.models import (
    CrawlResource,
    Heading,
    HreflangAlternate,
    HtmlDocument,
    HttpResponseFacts,
    Link,
    LinkHeaderEntry,
    RawArtifact,
    RobotsDirectives,
    TransformationStep,
    UrlReference,
    compose_provenance,
    utc_now,
)
from agentic_seo.models.base import EntityModel, deterministic_id
from agentic_seo.models.crawl import (
    DOCUMENT_UNAVAILABLE_FIELDS,
    NOT_SUPPORTED,
    FieldUnavailability,
    document_id_for,
    not_available,
    resource_id_for,
)
from agentic_seo.models.enums import CrawlRole, DocumentStatus, ProducerType, RenderMode, UnavailableReason
from agentic_seo.web.content import ContentDecodingError, decode_content_encoding, decode_text
from agentic_seo.web.html import extract_document
from agentic_seo.web.http_headers import parse_content_type, parse_http_date, parse_link_header, parse_x_robots_tag
from agentic_seo.web.urls import normalize_url

NORMALIZER_ID = "normalizers.http_exchange"
NORMALIZER_VERSION = "1.0.0"
DECODE_LIMIT_BYTES = 50 * 1024 * 1024
"""Upper bound for Content-Encoding decoding (a declared constant: part of the version)."""

HTML_MEDIA_TYPES = frozenset({"text/html", "application/xhtml+xml"})
LOCATOR = ""  # one exchange per envelope raw

NormalizedCrawlObject = CrawlResource | HtmlDocument


class ExchangeIntegrityError(ValueError):
    """The raws of a collection do not form well-defined HTTP exchanges (I-13)."""


class RawReader(Protocol):
    def raw_artifacts_of(self, collection_id: str) -> list[RawArtifact]: ...

    def read_raw_bytes(self, artifact: RawArtifact) -> bytes: ...


class CrawlNormalizationStore(RawReader, Protocol):
    def put_idempotent(self, obj: EntityModel) -> str: ...


@dataclass(frozen=True)
class HttpExchange:
    """One native HTTP exchange: its envelope and body RawArtifacts (in-memory only)."""

    envelope: RawArtifact
    body: RawArtifact


def _meta(artifact: RawArtifact, key: str) -> str:
    value = artifact.metadata.get(key)
    if not isinstance(value, str) or not value:
        raise ExchangeIntegrityError(f"raw artifact {artifact.id} has no metadata.{key}")
    return value


def _load_envelope(reader: RawReader, envelope: RawArtifact) -> dict[str, Any]:
    data = json.loads(reader.read_raw_bytes(envelope).decode("utf-8"))
    if not isinstance(data, dict) or data.get("envelope_version") != ENVELOPE_VERSION:
        raise ExchangeIntegrityError(f"raw artifact {envelope.id} is not an HTTP envelope v{ENVELOPE_VERSION}")
    return data


def resolve_exchanges(reader: RawReader, collection_id: str) -> list[HttpExchange]:
    """Pair every envelope with exactly one body of the same collection (I-13)."""
    envelopes: list[RawArtifact] = []
    bodies: dict[tuple[str, str, str], list[RawArtifact]] = {}
    for artifact in reader.raw_artifacts_of(collection_id):
        if artifact.source_id != SOURCE_ID:
            raise ExchangeIntegrityError(f"raw artifact {artifact.id} is not from source {SOURCE_ID}")
        role = _meta(artifact, "http_role")
        if role == "envelope":
            envelopes.append(artifact)
        elif role == "body":
            key = (_meta(artifact, "url"), _meta(artifact, "role"), artifact.raw_hash)
            bodies.setdefault(key, []).append(artifact)
        else:
            raise ExchangeIntegrityError(f"raw artifact {artifact.id} has unknown http_role {role!r}")

    exchanges: list[HttpExchange] = []
    for envelope in envelopes:
        data = _load_envelope(reader, envelope)
        key = (_meta(envelope, "url"), _meta(envelope, "role"), str(data.get("body_sha256")))
        candidates = bodies.get(key, [])
        if len(candidates) != 1:
            raise ExchangeIntegrityError(
                f"envelope {envelope.id}: expected exactly one body for {key[0]} ({key[1]}), found {len(candidates)}"
            )
        exchanges.append(HttpExchange(envelope=envelope, body=candidates.pop()))
    leftovers = [a.id for group in bodies.values() for a in group]
    if leftovers:
        raise ExchangeIntegrityError(f"bodies without an envelope: {sorted(leftovers)}")
    return sorted(exchanges, key=lambda e: (e.envelope.acquired_at, e.envelope.id))


def _headers(envelope: dict[str, Any], name: str) -> list[str]:
    lowered = name.lower()
    return [str(v) for k, v in envelope.get("headers", []) if str(k).lower() == lowered]


def _url_ref(raw: str, base: str) -> UrlReference:
    return UrlReference(raw=raw, url=normalize_url(raw, base))


def _robots_directives(bot: str | None, content: str) -> RobotsDirectives:
    directives = [" ".join(part.split()).lower() for part in content.split(",")]
    return RobotsDirectives(bot=bot, directives=[d for d in directives if d])


class HttpExchangeNormalizer:
    """``normalize_exchange(exchange) -> [CrawlResource, HtmlDocument?]`` (deterministic)."""

    id = NORMALIZER_ID
    version = NORMALIZER_VERSION

    def __init__(self, reader: RawReader, now: Callable[[], datetime] = utc_now) -> None:
        self.reader = reader
        self._now = now

    def normalize_exchange(self, exchange: HttpExchange) -> list[NormalizedCrawlObject]:
        envelope, body = exchange.envelope, exchange.body
        data = _load_envelope(self.reader, envelope)
        body_bytes = self.reader.read_raw_bytes(body)
        if data.get("body_sha256") != body.raw_hash or data.get("body_size") != body.size_bytes:
            raise ExchangeIntegrityError(f"envelope {envelope.id} does not describe body {body.id}")

        url_raw = str(data["requested_url"])
        url = normalize_url(url_raw)
        if url is None:
            raise ExchangeIntegrityError(f"envelope {envelope.id}: requested_url is not an http(s) URL")
        resource_id = resource_id_for(self.id, self.version, envelope.id, LOCATOR)
        response, charset_header = self._response(data, url)
        status, html = self._representation(response, body_bytes, charset_header)
        document_id = document_id_for(resource_id) if status is DocumentStatus.EXTRACTED else None

        step = TransformationStep(
            step_id=deterministic_id("step", self.id, self.version, envelope.id, LOCATOR),
            producer_type=ProducerType.NORMALIZER,
            producer_id=self.id,
            producer_version=self.version,
            input_ids=[envelope.id, body.id],
            input_hash=hashlib.sha256(f"{envelope.raw_hash}:{body.raw_hash}".encode()).hexdigest(),
            output_ids=[resource_id, *([document_id] if document_id else [])],
            parameters={"locator": LOCATOR, "decode_limit_bytes": DECODE_LIMIT_BYTES},
            executed_at=self._now(),
        )
        provenance = compose_provenance([envelope.provenance, body.provenance], step)
        common: dict[str, Any] = {
            "source_id": envelope.source_id,
            "collection_id": envelope.collection_id,
            "raw_artifact_id": envelope.id,
            "provenance": provenance,
        }
        resource = CrawlResource(
            id=resource_id,
            url=url,
            url_raw=url_raw,
            locator=LOCATOR,
            observed_at=datetime.fromisoformat(str(data["acquired_at"])),
            role=CrawlRole(_meta(envelope, "role")),
            response=response,
            document_status=status,
            # the native crawler does not record discovery depth in RAW (ADR-035 N-1)
            unavailable={"discovery_depth": NOT_SUPPORTED},
            **common,
        )
        if document_id is None or html is None:
            return [resource]
        return [resource, self._document(document_id, resource_id, url, html, response, common)]

    def _response(self, data: dict[str, Any], url: str) -> tuple[HttpResponseFacts, str | None]:
        content_type = next(iter(_headers(data, "Content-Type")), None)
        media_type, charset = parse_content_type(content_type)
        location_raw = data.get("location")
        last_modified_raw = next(iter(_headers(data, "Last-Modified")), None)
        link_entries = [
            LinkHeaderEntry(target=_url_ref(target, url), rel=rels, hreflang=hreflang)
            for value in _headers(data, "Link")
            for target, rels, hreflang in parse_link_header(value)
        ]
        robots = [
            RobotsDirectives(bot=b, directives=d) for b, d in map(parse_x_robots_tag, _headers(data, "X-Robots-Tag"))
        ]
        response = HttpResponseFacts(
            status_code=int(data["status_code"]),
            reason_phrase=data.get("reason_phrase"),
            http_version=data.get("http_version"),
            media_type=media_type,
            charset=charset,
            location_raw=location_raw,
            location=normalize_url(location_raw, url) if location_raw else None,
            x_robots_tag=robots,
            link_header=link_entries,
            last_modified_raw=last_modified_raw,
            last_modified=parse_http_date(last_modified_raw),
            content_encoding=data.get("content_encoding"),
            body_sha256=data["body_sha256"],
            body_size=int(data["body_size"]),
            body_truncated=bool(data["truncated"]),
        )
        return response, content_type

    @staticmethod
    def _representation(
        response: HttpResponseFacts, body: bytes, content_type: str | None
    ) -> tuple[DocumentStatus, str | None]:
        """Representation-gated, status-independent (ADR-036 I-4). No content sniffing."""
        if not body:
            return DocumentStatus.NO_BODY, None
        if response.media_type is None:
            return DocumentStatus.MEDIA_TYPE_UNDECLARED, None
        if response.media_type not in HTML_MEDIA_TYPES:
            return DocumentStatus.NOT_HTML, None
        try:
            decoded = decode_content_encoding(body, response.content_encoding, DECODE_LIMIT_BYTES)
        except ContentDecodingError:
            return DocumentStatus.UNDECODABLE, None
        return DocumentStatus.EXTRACTED, decode_text(decoded, content_type)

    @staticmethod
    def _document(
        document_id: str,
        resource_id: str,
        url: str,
        html: str,
        response: HttpResponseFacts,
        common: dict[str, Any],
    ) -> HtmlDocument:
        extracted = extract_document(html)
        # same base resolution as the crawler frontier (ADR-035 N-4)
        base = (normalize_url(extracted.base_href, url) if extracted.base_href else url) or url
        links = [
            Link(
                href_raw=link.href,
                url=normalize_url(link.href, base),
                tag=link.tag,  # type: ignore[arg-type]  # extractor yields only a / area / link
                rel=list(link.rel),
                anchor_text=link.text,
                ordinal=i,
            )
            for i, link in enumerate(extracted.links)
        ]
        unavailable: dict[str, FieldUnavailability] = {}
        if response.body_truncated:
            # lists are lower bounds; a scalar is authoritative only if it was found (first occurrence)
            scalars = {
                "html_lang": extracted.html_lang,
                "base_href": extracted.base_href,
                "meta_refresh": extracted.meta_refresh,
            }
            for name in sorted(DOCUMENT_UNAVAILABLE_FIELDS):
                if name not in scalars or scalars[name] is None:
                    unavailable[name] = not_available(UnavailableReason.BODY_TRUNCATED)
        return HtmlDocument(
            id=document_id,
            resource_id=resource_id,
            render_mode=RenderMode.RAW_HTML,
            titles=extracted.titles,
            meta_descriptions=extracted.meta_descriptions,
            meta_robots=[
                _robots_directives(None if name == "robots" else name, content)
                for name, content in extracted.meta_robots
            ],
            canonicals=[_url_ref(href, base) for href in extracted.canonicals],
            hreflang=[HreflangAlternate(hreflang=lang, href=_url_ref(href, base)) for lang, href in extracted.hreflang],
            headings=[Heading(level=level, text=text) for level, text in extracted.headings],
            html_lang=extracted.html_lang,
            base_href=_url_ref(extracted.base_href, url) if extracted.base_href else None,
            meta_refresh=extracted.meta_refresh,
            rel_next=[_url_ref(href, base) for href in extracted.rel_next],
            rel_prev=[_url_ref(href, base) for href in extracted.rel_prev],
            amphtml=[_url_ref(href, base) for href in extracted.amphtml],
            links=links,
            unavailable=unavailable,
            **common,
        )


def normalize_collection(
    store: CrawlNormalizationStore,
    collection_id: str,
    normalizer: HttpExchangeNormalizer | None = None,
) -> list[NormalizedCrawlObject]:
    """Normalize every exchange of a native crawl collection and persist it idempotently."""
    normalizer = normalizer or HttpExchangeNormalizer(store)
    objects: list[NormalizedCrawlObject] = []
    for exchange in resolve_exchanges(store, collection_id):
        for obj in normalizer.normalize_exchange(exchange):
            store.put_idempotent(obj)
            objects.append(obj)
    return objects
