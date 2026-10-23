"""Typed, versioned data contracts (spec §5-§15). This package imports nothing else from agentic_seo."""

from agentic_seo.models.ai_visibility import AIVisibilityObservation, Citation, EntityMention
from agentic_seo.models.analytics import AnalyticsData
from agentic_seo.models.base import (
    SCHEMA_VERSION,
    AgenticBaseModel,
    EntityModel,
    ValueObject,
    new_id,
    pin,
    split_pinned_ref,
    utc_now,
)
from agentic_seo.models.collection import (
    Collection,
    CollectionAttempt,
    CoverageReport,
    FailedUnit,
    ImportCatalogRef,
    ImportEvidence,
    ImportMetadataEntry,
    ImportMetadataEnvelope,
    ImportMetadataGroup,
    SkippedUnit,
    check_collection_revision,
    compute_request_fingerprint,
)
from agentic_seo.models.crawl import (
    CrawlResource,
    FieldUnavailability,
    Heading,
    HreflangAlternate,
    HtmlDocument,
    HttpResponseFacts,
    Link,
    LinkHeaderEntry,
    RobotsDirectives,
    UrlReference,
)
from agentic_seo.models.diagnosis import Diagnosis
from agentic_seo.models.entity import Entity, EntityRelationship
from agentic_seo.models.experiment import ArmSpec, Experiment, ExperimentResult
from agentic_seo.models.finding import Finding
from agentic_seo.models.llm import LLMCall
from agentic_seo.models.metric import Metric, Period
from agentic_seo.models.normalization import NormalizationOutcome
from agentic_seo.models.project import Project
from agentic_seo.models.provenance import (
    Evidence,
    EvidenceLink,
    Provenance,
    TransformationStep,
    compose_provenance,
    semantically_equal,
)
from agentic_seo.models.raw_artifact import RawArtifact
from agentic_seo.models.recommendation import Outcome, Recommendation, ValidationPlan
from agentic_seo.models.report import AuditReport
from agentic_seo.models.run import Run
from agentic_seo.models.search import SearchPerformance
from agentic_seo.models.source import Source
from agentic_seo.models.state import ErrorRecord, PendingAction, StepRecord, WorkflowState
from agentic_seo.models.tools import ToolResult, ToolSpec

ENTITY_MODELS: tuple[type[EntityModel], ...] = (
    Project,
    Run,
    Source,
    Collection,
    RawArtifact,
    NormalizationOutcome,
    Evidence,
    Metric,
    SearchPerformance,
    CrawlResource,
    HtmlDocument,
    AnalyticsData,
    Entity,
    AIVisibilityObservation,
    Finding,
    Diagnosis,
    Recommendation,
    LLMCall,
    Experiment,
    AuditReport,
)
"""Entities per spec §5 (v3.1). Referenced by id, never nested inside another entity."""

VALUE_OBJECT_MODELS: tuple[type[ValueObject], ...] = (
    Period,
    CollectionAttempt,
    CoverageReport,
    FailedUnit,
    SkippedUnit,
    ImportCatalogRef,
    ImportEvidence,
    ImportMetadataEntry,
    ImportMetadataGroup,
    ImportMetadataEnvelope,
    FieldUnavailability,
    UrlReference,
    RobotsDirectives,
    LinkHeaderEntry,
    HttpResponseFacts,
    Heading,
    HreflangAlternate,
    Link,
    Provenance,
    TransformationStep,
    ValidationPlan,
    Outcome,
    Citation,
    EntityMention,
    EntityRelationship,
    EvidenceLink,
    ArmSpec,
    ExperimentResult,
    StepRecord,
    PendingAction,
    ErrorRecord,
    ToolSpec,
    ToolResult,
)
"""Value objects per spec §5 (v3.1), except ``RuleParams`` which lives in ``agentic_seo.protocols``."""

STATE_MODELS: tuple[type[AgenticBaseModel], ...] = (WorkflowState,)

PUBLIC_MODELS: tuple[type[AgenticBaseModel], ...] = ENTITY_MODELS + VALUE_OBJECT_MODELS + STATE_MODELS

__all__ = [
    "ENTITY_MODELS",
    "PUBLIC_MODELS",
    "SCHEMA_VERSION",
    "STATE_MODELS",
    "VALUE_OBJECT_MODELS",
    "AIVisibilityObservation",
    "AgenticBaseModel",
    "AnalyticsData",
    "ArmSpec",
    "AuditReport",
    "Citation",
    "Collection",
    "CollectionAttempt",
    "CoverageReport",
    "CrawlResource",
    "Diagnosis",
    "Entity",
    "EntityMention",
    "EntityModel",
    "EntityRelationship",
    "ErrorRecord",
    "Evidence",
    "EvidenceLink",
    "Experiment",
    "ExperimentResult",
    "FailedUnit",
    "FieldUnavailability",
    "Finding",
    "Heading",
    "HreflangAlternate",
    "HtmlDocument",
    "HttpResponseFacts",
    "ImportCatalogRef",
    "ImportEvidence",
    "ImportMetadataEntry",
    "ImportMetadataEnvelope",
    "ImportMetadataGroup",
    "LLMCall",
    "Link",
    "LinkHeaderEntry",
    "Metric",
    "NormalizationOutcome",
    "Outcome",
    "PendingAction",
    "Period",
    "Project",
    "Provenance",
    "RawArtifact",
    "Recommendation",
    "RobotsDirectives",
    "Run",
    "SearchPerformance",
    "SkippedUnit",
    "Source",
    "StepRecord",
    "ToolResult",
    "ToolSpec",
    "TransformationStep",
    "UrlReference",
    "ValidationPlan",
    "ValueObject",
    "WorkflowState",
    "check_collection_revision",
    "compose_provenance",
    "compute_request_fingerprint",
    "new_id",
    "pin",
    "semantically_equal",
    "split_pinned_ref",
    "utc_now",
]
