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
