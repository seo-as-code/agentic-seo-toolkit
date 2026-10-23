"""Normalized crawl model (ADR-036, D-1): CrawlResource, HttpResponseFacts, HtmlDocument, Link.

Acquisition objects (``provenance.run_id is None``), immutable and deterministic:

- ``CrawlResource``: what **one source** reported about **one URL** during **one acquisition**
  (one Collection): crawl context plus ``HttpResponseFacts`` (``None`` only when the source
  itself reports the URL without a response). Native skipped or failed URLs are not resources:
  they live in ``Collection.coverage`` (ADR-035).
- ``HtmlDocument``: an HTML **representation** extracted from a resource, whatever its HTTP
  status (a 404 with an HTML body has a document). ``CrawlResource.document_status`` explains
  every resource without one. No content sniffing.
- ``Link``: one URL reference occurrence inside a document. ``LinkEdge`` (the aggregated graph)
  is an analysis structure and is never persisted here.

URL terminology (ADR-036 I-2): ``url`` fields hold the **normalized URL** (the technical join
key produced by ``web.urls.normalize_url``); ``*_raw``/``raw`` hold the URL as the source gave
it; **canonical URL** means only the ``rel=canonical`` signal (``HtmlDocument.canonicals`` and
``HttpResponseFacts.link_header`` entries with ``rel=canonical``).

Absence (ADR-036 D-1e): a field not listed in ``unavailable`` is authoritative, so ``None`` or
``[]`` means *observed absent*. ``not_supported``: the source never provides it (value must be
empty). ``not_available`` + reason: the source could, but this acquisition cannot tell the full
value (scalars must be ``None``; lists are lower bounds). ``mapping_unverified`` (ADR-039): the
data is in the RAW but its mapping is not verified, so the field is not authoritative and **not**
absent (value must be empty, no reason). The native crawler never uses it.

No analysis fields here (no indexability, inlinks, word counts, duplicates or judgments).
The legacy ``Page`` model is superseded by ``HtmlDocument`` for crawl snapshots; ``Page`` stays an
undefined, reserved future concept.
"""

from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import Field, model_validator

from agentic_seo.models.base import EntityModel, Sha256, UtcDatetime, ValueObject, deterministic_id
from agentic_seo.models.enums import (
    CrawlRole,
    DocumentStatus,
    RenderMode,
    Unavailability,
    UnavailableReason,
)
from agentic_seo.models.provenance import Provenance


class FieldUnavailability(ValueObject):
    availability: Unavailability
    reason: UnavailableReason | None = None

    @model_validator(mode="after")
    def _check_reason(self) -> Self:
        if self.availability is Unavailability.NOT_SUPPORTED and self.reason is not None:
            raise ValueError("a not_supported field has no reason")
        if self.availability is Unavailability.NOT_AVAILABLE and self.reason is None:
            raise ValueError("a not_available field requires a reason")
        if self.availability is Unavailability.MAPPING_UNVERIFIED and self.reason is not None:
            raise ValueError("a mapping_unverified field has no reason")
        return self


NOT_SUPPORTED = FieldUnavailability(availability=Unavailability.NOT_SUPPORTED)


def not_available(reason: UnavailableReason) -> FieldUnavailability:
    return FieldUnavailability(availability=Unavailability.NOT_AVAILABLE, reason=reason)


class UrlReference(ValueObject):
    """A URL as written by the source (``raw``) and its normalized form (``url``; ``None`` if not http(s))."""

    raw: str
    url: str | None = None


class RobotsDirectives(ValueObject):
    """Directives from one ``<meta name=…>`` robots tag or one ``X-Robots-Tag`` value.

    ``bot`` is ``None`` for the generic form (``name="robots"`` / no user-agent prefix). Directives
    are lower-cased tokens as written (``noindex``, ``max-snippet:10``); never interpreted here.
    """

    bot: str | None = None
    directives: list[str] = Field(default_factory=list)


class LinkHeaderEntry(ValueObject):
    """One entry of an HTTP ``Link`` header (RFC 8288), e.g. ``<…>; rel="canonical"``."""

    target: UrlReference
    rel: list[str] = Field(default_factory=list)
    hreflang: str | None = None


class HttpResponseFacts(ValueObject):
    status_code: int = Field(ge=100, le=599)
    reason_phrase: str | None = None
    http_version: str | None = None
    media_type: str | None = None  # lower-cased, parameters removed
    charset: str | None = None
    location_raw: str | None = None
    location: str | None = None  # normalized URL of location_raw
    x_robots_tag: list[RobotsDirectives] = Field(default_factory=list)
    link_header: list[LinkHeaderEntry] = Field(default_factory=list)
    last_modified_raw: str | None = None
    last_modified: UtcDatetime | None = None
    content_encoding: str | None = None
    body_sha256: Sha256 | None = None
    body_size: int | None = Field(default=None, ge=0)
    body_truncated: bool | None = None


class Heading(ValueObject):
    level: int = Field(ge=1, le=6)
    text: str


class HreflangAlternate(ValueObject):
    hreflang: str = Field(min_length=1)
    href: UrlReference


class Link(ValueObject):
    """One URL reference occurrence in a document (``<a>``, ``<area>`` or a relevant ``<link>``)."""

    href_raw: str = Field(min_length=1)
    url: str | None = None  # normalized; None when not an http(s) URL (mailto:, javascript:…)
    tag: Literal["a", "area", "link"]
    attribute: Literal["href"] = "href"
    rel: list[str] = Field(default_factory=list)
    anchor_text: str | None = None  # whitespace-collapsed text of <a>; None for area/link
    ordinal: int = Field(ge=0)


def _value_at(obj: Any, path: str) -> Any:
    value = obj
    for part in path.split("."):
        if value is None:
            return None
        value = getattr(value, part)
    return value


def _check_unavailable(obj: Any, unavailable: dict[str, FieldUnavailability], allowed: frozenset[str]) -> None:
    for path, state in unavailable.items():
        if path not in allowed:
            raise ValueError(f"{path!r} cannot be declared unavailable on {type(obj).__name__}")
        value = _value_at(obj, path)
        is_list = isinstance(value, list)
        if state.availability is Unavailability.NOT_SUPPORTED and value not in (None, []):
            raise ValueError(f"{path} is not_supported but has a value")
        if state.availability is Unavailability.NOT_AVAILABLE and not is_list and value is not None:
            raise ValueError(f"{path} is not_available: a scalar must be None (lists are lower bounds)")
        if state.availability is Unavailability.MAPPING_UNVERIFIED and value not in (None, []):
            raise ValueError(f"{path} is mapping_unverified but has a value")


def _check_acquisition_provenance(obj: Any, anchor: str) -> None:
    prov: Provenance = obj.provenance
    if prov.run_id is not None:
        raise ValueError(f"{type(obj).__name__} is acquisition data: provenance.run_id must be None")
    if prov.collection_ids != [obj.collection_id]:
        raise ValueError(f"{type(obj).__name__} provenance must cite exactly its collection")
    if obj.source_id not in prov.source_ids:
        raise ValueError(f"{type(obj).__name__} provenance must include its source_id")
    if anchor not in prov.raw_artifact_ids:
        raise ValueError(f"{type(obj).__name__} provenance must include its anchor raw artifact")


RESOURCE_UNAVAILABLE_FIELDS = frozenset(
    {"discovery_depth"}
    | {
        f"response.{name}"
        for name in HttpResponseFacts.model_fields
        if name != "status_code"  # a response always has a status
    }
)
DOCUMENT_UNAVAILABLE_FIELDS = frozenset(
    {
        "titles",
        "meta_descriptions",
        "meta_robots",
        "canonicals",
        "hreflang",
        "headings",
        "html_lang",
        "base_href",
        "meta_refresh",
        "rel_next",
        "rel_prev",
        "amphtml",
        "links",
    }
)


def resource_id_for(normalizer_id: str, normalizer_version: str, anchor_raw_artifact_id: str, locator: str) -> str:
    """Deterministic ``CrawlResource`` id (ADR-036 I-12)."""
    return deterministic_id("crs", normalizer_id, normalizer_version, anchor_raw_artifact_id, locator)


def document_id_for(resource_id: str) -> str:
    """Deterministic ``HtmlDocument`` id: at most one document per resource by construction."""
    return deterministic_id("doc", resource_id)


class CrawlResource(EntityModel):
    url: str = Field(min_length=1)  # normalized URL (join key), not a canonical URL
    url_raw: str = Field(min_length=1)
    source_id: str = Field(min_length=1)  # provider (Source.id)
    collection_id: str = Field(min_length=1)
    raw_artifact_id: str = Field(min_length=1)  # anchor raw (native: the HTTP envelope)
    locator: str = ""  # position inside the anchor raw ("" when the raw is a single exchange)
    observed_at: UtcDatetime
    role: CrawlRole
    discovery_depth: int | None = Field(default=None, ge=0)
    depth_semantics: str | None = None
    response: HttpResponseFacts | None = None
    no_response: str | None = None  # source-reported reason when response is None
    document_status: DocumentStatus
    unavailable: dict[str, FieldUnavailability] = Field(default_factory=dict)
    provenance: Provenance

    @model_validator(mode="after")
    def _check(self) -> Self:
        _check_acquisition_provenance(self, self.raw_artifact_id)
        if (self.response is None) != (self.no_response is not None):
            raise ValueError("no_response is set if and only if response is None")
        if self.response is None and self.document_status not in (DocumentStatus.NO_BODY, DocumentStatus.NOT_SUPPORTED):
            raise ValueError("a resource without a response cannot have an HTML representation")
        if self.discovery_depth is not None and not self.depth_semantics:
            raise ValueError("discovery_depth requires depth_semantics")
        _check_unavailable(self, self.unavailable, RESOURCE_UNAVAILABLE_FIELDS)
        return self


class HtmlDocument(EntityModel):
    resource_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    collection_id: str = Field(min_length=1)
    raw_artifact_id: str = Field(min_length=1)  # same anchor as the resource
    render_mode: RenderMode
    titles: list[str] = Field(default_factory=list)
    meta_descriptions: list[str] = Field(default_factory=list)
    meta_robots: list[RobotsDirectives] = Field(default_factory=list)
    canonicals: list[UrlReference] = Field(default_factory=list)  # rel=canonical: the SEO signal
    hreflang: list[HreflangAlternate] = Field(default_factory=list)
    headings: list[Heading] = Field(default_factory=list)
    html_lang: str | None = None
    base_href: UrlReference | None = None
    meta_refresh: str | None = None  # content attribute as written
    rel_next: list[UrlReference] = Field(default_factory=list)
    rel_prev: list[UrlReference] = Field(default_factory=list)
    amphtml: list[UrlReference] = Field(default_factory=list)
    links: list[Link] = Field(default_factory=list)
    unavailable: dict[str, FieldUnavailability] = Field(default_factory=dict)
    provenance: Provenance

    @model_validator(mode="after")
    def _check(self) -> Self:
        _check_acquisition_provenance(self, self.raw_artifact_id)
        if self.id != document_id_for(self.resource_id):
            raise ValueError("HtmlDocument.id must be document_id_for(resource_id)")
        if [link.ordinal for link in self.links] != list(range(len(self.links))):
            raise ValueError("link ordinals must be 0..n-1 in document order")
        _check_unavailable(self, self.unavailable, DOCUMENT_UNAVAILABLE_FIELDS)
        return self


__all__ = [
    "DOCUMENT_UNAVAILABLE_FIELDS",
    "NOT_SUPPORTED",
    "RESOURCE_UNAVAILABLE_FIELDS",
    "CrawlResource",
    "FieldUnavailability",
    "Heading",
    "HreflangAlternate",
    "HtmlDocument",
    "HttpResponseFacts",
    "Link",
    "LinkHeaderEntry",
    "RobotsDirectives",
    "UrlReference",
    "document_id_for",
    "not_available",
    "resource_id_for",
]
