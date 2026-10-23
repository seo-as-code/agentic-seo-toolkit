"""Closed taxonomies for Phase 0 (spec §6). Extending any of them requires an ADR."""

from __future__ import annotations

from enum import StrEnum


class SourceType(StrEnum):
    GSC = "gsc"
    GA4 = "ga4"
    CRUX = "crux"
    SCREAMING_FROG = "screaming_frog"
    DATAFORSEO = "dataforseo"
    SERP = "serp"
    WEB_SEARCH = "web_search"
    LLM_RESPONSE = "llm_response"
    CRAWLER = "crawler"
    MANUAL = "manual"
    FIXTURE = "fixture"


class FindingCategory(StrEnum):
    TECHNICAL_SEO = "technical_seo"
    CONTENT = "content"
    PERFORMANCE = "performance"
    ENTITY = "entity"
    SEARCH = "search"
    GEO = "geo"
    CITATION = "citation"
    RECOMMENDATION = "recommendation"
    LOCAL = "local"
    INTERNATIONAL = "international"


class Severity(StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Priority(StrEnum):
    P0 = "p0"
    P1 = "p1"
    P2 = "p2"
    P3 = "p3"


class Effort(StrEnum):
    XS = "xs"
    S = "s"
    M = "m"
    L = "l"
    XL = "xl"


class ProducerType(StrEnum):
    """Origin: who produced an object (ADR-014)."""

    COLLECTOR = "collector"
    NORMALIZER = "normalizer"
    ANALYZER = "analyzer"
    RULE = "rule"
    LLM = "llm"
    HUMAN = "human"
    AGENT = "agent"
    REPORTER = "reporter"  # ADR-023: assembles AuditReport manifests


class EvidenceNature(StrEnum):
    """Epistemological nature of evidence (ADR-014). Independent from its origin."""

    OBSERVATIONAL = "observational"
    EXPERIMENTAL = "experimental"
    DERIVED = "derived"


class EvidencePolarity(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    NEUTRAL = "neutral"


class ConfidenceMethod(StrEnum):
    """How a ``confidence`` value was obtained (ADR-013)."""

    DETERMINISTIC = "deterministic"
    HEURISTIC = "heuristic"
    EXPERT_JUDGMENT = "expert_judgment"
    LLM_SELF_REPORTED = "llm_self_reported"
    STATISTICAL = "statistical"
    CALIBRATED = "calibrated"


class CausalClaimLevel(StrEnum):
    CORRELATION = "correlation"
    PLAUSIBLE_CAUSE = "plausible_cause"
    CONFIRMED_CAUSE = "confirmed_cause"


class ExperimentDesign(StrEnum):
    AB_TEST = "ab_test"
    PRE_POST = "pre_post"
    DIFFERENCE_IN_DIFFERENCES = "difference_in_differences"
    CONTROLLED_OFFLINE = "controlled_offline"
    OBSERVATIONAL_STUDY = "observational_study"


class ExperimentStatus(StrEnum):
    DESIGNED = "designed"
    RUNNING = "running"
    COMPLETED = "completed"
    INCONCLUSIVE = "inconclusive"
    ABORTED = "aborted"


class RecommendationStatus(StrEnum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    SHIPPED = "shipped"
    VERIFIED = "verified"
    NOT_EFFECTIVE = "not_effective"


class CollectionStatus(StrEnum):
    """Lifecycle of a Collection, i.e. of one acquisition (ADR-028, ADR-034).

    ``requested → acquiring → complete | partial | failed``; ``requested → not_attempted``.
    Terminal states are final. An empty response is **not** a status: it is a ``complete``
    collection whose attempt outcome is ``AcquisitionOutcome.OK_EMPTY``.
    """

    REQUESTED = "requested"
    ACQUIRING = "acquiring"
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"
    NOT_ATTEMPTED = "not_attempted"


class CollectionMode(StrEnum):
    """How a Collection acquires its data (``COLLECTOR_ARCHITECTURE.md`` §4.4, ADR-040 D-A6).

    Mandatory and immutable; part of ``request_fingerprint``. That a mode is admitted by the
    capability is checked by whoever creates the Collection (it needs the catalog).
    """

    PULL_API = "pull_api"
    IMPORT_EXPORT = "import_export"
    CRAWL = "crawl"
    MANUAL_ENTRY = "manual_entry"


class ImportEntryState(StrEnum):
    """State of one ``import_metadata`` entry (ADR-038 A1). ``unknown`` is never ``false``."""

    KNOWN = "known"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class ImportEntryBasis(StrEnum):
    """Why a ``known`` entry is known (ADR-038 A1). ``known`` is not the same as verified."""

    DECLARED = "declared"
    ARTIFACT_VERIFIED = "artifact_verified"


class MeasurementKind(StrEnum):
    """How the source data was measured: exactly the 13 kinds of ``COLLECTOR_ARCHITECTURE.md`` §7.

    Never mix kinds without declaring it. Whether a kind belongs to a capability or to each of its
    outputs is still open (SPEC-PIPE-001 §8); this enum does not decide it.
    """

    FIELD = "field"
    LAB = "lab"
    GOOGLE_INTERPRETATION = "google_interpretation"
    VALIDATION = "validation"
    SEARCH_REPORTED = "search_reported"
    SERP_OBSERVATION = "serp_observation"
    THIRD_PARTY_ESTIMATE = "third_party_estimate"
    CRAWL_OBSERVATION = "crawl_observation"
    LOG_OBSERVATION = "log_observation"
    ANALYTICS = "analytics"
    LISTING_OBSERVATION = "listing_observation"
    WEB_EVIDENCE = "web_evidence"
    AI_ANSWER = "ai_answer"


class NormalizationOutcomeKind(StrEnum):
    """Result of interpreting the raws of one Collection (ADR-039, ADR-041). No third state."""

    NORMALIZED = "normalized"
    REJECTED = "rejected"  # framing failure only: the units cannot be established


class DiscardReason(StrEnum):
    """Why one unit was discarded during a normalization (ADR-041, SPEC-PIPE-001 C6). Closed set.

    A defect in what the source sent (404, empty or truncated body…) is data, never a discard.
    """

    UNIT_INCOMPLETE = "unit_incomplete"  # a part of the unit is missing
    UNIT_AMBIGUOUS = "unit_ambiguous"  # the parts cannot be paired uniquely (one too many, not one missing)
    UNIT_MALFORMED = "unit_malformed"  # the unit cannot be read
    UNIT_INVALID = "unit_invalid"  # the unit reads but violates the normalized model
    UNIT_UNSUPPORTED = "unit_unsupported"  # a version or form this normalizer does not interpret


class AcquisitionOutcome(StrEnum):
    """Result of one acquisition attempt, task or page (ADR-028, ``COLLECTOR_ARCHITECTURE.md`` §6.2)."""

    OK = "ok"
    OK_EMPTY = "ok_empty"
    RATE_LIMITED = "rate_limited"
    QUOTA_EXCEEDED = "quota_exceeded"
    AUTH_FAILED = "auth_failed"
    PERMISSION_DENIED = "permission_denied"
    TIMEOUT = "timeout"
    SOURCE_UNAVAILABLE = "source_unavailable"
    MALFORMED_RESPONSE = "malformed_response"
    NOT_FOUND = "not_found"
    UNSUPPORTED_REQUEST = "unsupported_request"
    CANCELLED = "cancelled"


class SkipReason(StrEnum):
    """Why a unit of an acquisition was deliberately not requested (policy, ADR-035).

    A skip is neither a transport failure (``AcquisitionOutcome``) nor a received response.
    """

    ROBOTS_DISALLOWED = "robots_disallowed"
    OUT_OF_SCOPE = "out_of_scope"
    MAX_PAGES = "max_pages"
    MAX_DEPTH = "max_depth"
    DUPLICATE = "duplicate"


class CrawlRole(StrEnum):
    """Why a URL was requested during a crawl acquisition (ADR-035 raw ``metadata.role``)."""

    PAGE = "page"
    ROBOTS = "robots"
    SITEMAP = "sitemap"


class DocumentStatus(StrEnum):
    """Why an ``HtmlDocument`` does or does not exist for a ``CrawlResource`` (ADR-036).

    Independent of the HTTP status: a 404 with an HTML body is ``extracted``.
    """

    EXTRACTED = "extracted"
    NOT_HTML = "not_html"  # declared media type is not HTML
    MEDIA_TYPE_UNDECLARED = "media_type_undeclared"  # no Content-Type; no content sniffing
    NO_BODY = "no_body"  # empty body, or no response at all
    UNDECODABLE = "undecodable"  # Content-Encoding could not be decoded within bounds
    NOT_SUPPORTED = "not_supported"  # the source provides no representation for this resource


class RenderMode(StrEnum):
    RAW_HTML = "raw_html"
    RENDERED_DOM = "rendered_dom"


class Unavailability(StrEnum):
    """Why a normalized field is not authoritative (ADR-036 D-1e as amended by ADR-039); not ``DataAvailability``.

    Only ``not_supported`` and ``not_available`` mean the data is absent. ``mapping_unverified``
    means the data is in the RAW but its mapping to the canonical field is not verified.
    """

    NOT_SUPPORTED = "not_supported"  # the source never provides the field
    NOT_AVAILABLE = "not_available"  # the source could, but this acquisition cannot tell the full value
    MAPPING_UNVERIFIED = "mapping_unverified"  # in the RAW; mapping not verified (value empty, no reason)


class UnavailableReason(StrEnum):
    """Closed reasons for ``Unavailability.NOT_AVAILABLE`` (ADR-036)."""

    BODY_TRUNCATED = "body_truncated"
    BODY_UNDECODABLE = "body_undecodable"
    SOURCE_TRUNCATED = "source_truncated"
    FEATURE_DISABLED = "feature_disabled"
