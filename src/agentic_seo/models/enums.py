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
