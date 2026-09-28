"""Valid-instance factories for every model. Synthetic data only."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from agentic_seo.models import (
    AIVisibilityObservation,
    AnalyticsData,
    ArmSpec,
    AuditReport,
    Citation,
    Collection,
    Diagnosis,
    Entity,
    EntityMention,
    EntityRelationship,
    ErrorRecord,
    Evidence,
    EvidenceLink,
    Experiment,
    ExperimentResult,
    Finding,
    LLMCall,
    Metric,
    Outcome,
    Page,
    PendingAction,
    Period,
    Project,
    Provenance,
    RawArtifact,
    Recommendation,
    Run,
    SearchPerformance,
    Source,
    StepRecord,
    ToolResult,
    ToolSpec,
    TransformationStep,
    ValidationPlan,
    WorkflowState,
)
from agentic_seo.models.enums import (
    CausalClaimLevel,
    ConfidenceMethod,
    Effort,
    EvidenceNature,
    EvidencePolarity,
    ExperimentDesign,
    FindingCategory,
    Priority,
    ProducerType,
    Severity,
    SourceType,
)

T0 = datetime(2026, 9, 1, 8, 0, tzinfo=UTC)
T1 = datetime(2026, 9, 10, 8, 0, tzinfo=UTC)
SHA = "a" * 64
RUN_ID = "run_1"
SOURCE_ID = "gsc"
COLLECTION_ID = "col_1"
RAW_ID = "raw_1"


def period() -> Period:
    return Period(start=date(2026, 9, 1), end=date(2026, 9, 5))


def step(producer: ProducerType = ProducerType.COLLECTOR, step_id: str = "step_1") -> TransformationStep:
    return TransformationStep(
        step_id=step_id, producer_type=producer, producer_id="test", producer_version="0", executed_at=T0
    )


def provenance(run_id: str = RUN_ID) -> Provenance:
    """Analysis provenance (belongs to a run)."""
    return Provenance(
        source_ids=[SOURCE_ID],
        collection_ids=[COLLECTION_ID],
        raw_artifact_ids=[RAW_ID],
        run_id=run_id,
        steps=[step()],
    )


def acquisition_provenance() -> Provenance:
    """Acquisition provenance (belongs to a collection, no run)."""
    return Provenance(
        source_ids=[SOURCE_ID], collection_ids=[COLLECTION_ID], raw_artifact_ids=[RAW_ID], run_id=None, steps=[step()]
    )


def project(**kw: Any) -> Project:
    return Project(**{"id": "prj_1", "name": "Example", "domain": "example.com", "languages": ["es"], **kw})


def run(**kw: Any) -> Run:
    base = {
        "id": RUN_ID,
        "project_id": "prj_1",
        "started_at": T0,
        "period": period(),
        "config_snapshot_hash": "h",
        "code_version": "0.1.0",
    }
    return Run(**{**base, **kw})


def source(**kw: Any) -> Source:
    base = {"id": SOURCE_ID, "name": "Google Search Console", "source_type": SourceType.GSC}
    return Source(**{**base, **kw})


def collection(**kw: Any) -> Collection:
    base = {
        "id": COLLECTION_ID,
        "project_id": "prj_1",
        "source_id": SOURCE_ID,
        "capability_id": "search.performance",
        "requested_at": T0,
    }
    return Collection(**{**base, **kw})


def raw_artifact(**kw: Any) -> RawArtifact:
    base = {
        "id": RAW_ID,
        "collection_id": COLLECTION_ID,
        "source_id": SOURCE_ID,
        "raw_location": "file:///tmp/x.csv",
        "raw_hash": SHA,
        "acquired_at": T0,
        "size_bytes": 10,
        "provenance": acquisition_provenance(),
    }
    return RawArtifact(**{**base, **kw})


def evidence(**kw: Any) -> Evidence:
    base = {
        "id": "evd_1",
        "nature": EvidenceNature.OBSERVATIONAL,
        "origin": ProducerType.COLLECTOR,
        "source_id": SOURCE_ID,
        "raw_artifact_id": RAW_ID,
        "locator": {"row": "2"},
        "observed_value": 0.003,
        "provenance": provenance(),
    }
    return Evidence(**{**base, **kw})


def metric(**kw: Any) -> Metric:
    base = {
        "id": "met_1",
        "name": "ctr",
        "value": 0.003,
        "unit": "ratio",
        "period": period(),
        "source_id": SOURCE_ID,
        "provenance": provenance(),
    }
    return Metric(**{**base, **kw})


def page(**kw: Any) -> Page:
    base = {
        "id": "pag_1",
        "url": "https://example.com/",
        "observed_at": T0,
        "source_id": SOURCE_ID,
        "raw_artifact_id": RAW_ID,
    }
    return Page(**{**base, **kw})


def search_performance(**kw: Any) -> SearchPerformance:
    base = {
        "id": "sp_1",
        "date": date(2026, 9, 1),
        "query": "q",
        "page": "https://example.com/",
        "clicks": 1,
        "impressions": 100,
        "ctr": 0.01,
        "position": 3.0,
        "source_id": SOURCE_ID,
        "raw_artifact_id": RAW_ID,
        "provenance": acquisition_provenance(),
    }
    return SearchPerformance(**{**base, **kw})


def analytics(**kw: Any) -> AnalyticsData:
    base = {
        "id": "ga_1",
        "period": period(),
        "metrics": {"sessions": 10.0},
        "source_id": SOURCE_ID,
        "raw_artifact_id": RAW_ID,
        "provenance": acquisition_provenance(),
    }
    return AnalyticsData(**{**base, **kw})


def entity(**kw: Any) -> Entity:
    base = {
        "id": "ent_1",
        "name": "Example SL",
        "type": "Organization",
        "relationships": [EntityRelationship(type="sameAs", target_entity_id="ent_2")],
        "provenance": provenance(),
    }
    return Entity(**{**base, **kw})


def ai_visibility(**kw: Any) -> AIVisibilityObservation:
    base = {
        "id": "aiv_1",
        "query": "mejor empresa de reformas",
        "engine": "perplexity",
        "observed_at": T0,
        "repetition_index": 1,
        "repetitions_total": 3,
        "entities_mentioned": [EntityMention(entity_id="ent_1", position=1)],
        "citations": [Citation(url="https://example.com/", domain="example.com", position=1)],
        "visibility": "cited",
        "source_id": SOURCE_ID,
        "raw_artifact_id": RAW_ID,
    }
    return AIVisibilityObservation(**{**base, **kw})


def finding(**kw: Any) -> Finding:
    base = {
        "id": "fnd_1",
        "code": "SEARCH.CTR_BELOW_EXPECTED",
        "title": "CTR low",
        "category": FindingCategory.SEARCH,
        "severity": Severity.MEDIUM,
        "rule_id": "rules.ctr_opportunity",
        "rule_version": "0.1.0",
        "producer_type": ProducerType.RULE,
        "evidence_ids": ["evd_1"],
        "confidence": 1.0,
        "confidence_method": ConfidenceMethod.DETERMINISTIC,
        "confidence_basis": "threshold check",
        "provenance": provenance(),
        "run_id": RUN_ID,
        "created_at": T0,
    }
    return Finding(**{**base, **kw})


def diagnosis(**kw: Any) -> Diagnosis:
    base = {
        "id": "dgn_1",
        "statement": "Snippet does not match intent",
        "supporting_finding_ids": ["fnd_1"],
        "evidence": [EvidenceLink(evidence_id="evd_1", polarity=EvidencePolarity.SUPPORTS)],
        "causal_claim_level": CausalClaimLevel.CORRELATION,
        "impact": "Lost clicks",
        "confidence": 0.5,
        "confidence_method": ConfidenceMethod.EXPERT_JUDGMENT,
        "confidence_basis": "analyst review",
        "producer_type": ProducerType.HUMAN,
    }
    return Diagnosis(**{**base, **kw})


def validation_plan(**kw: Any) -> ValidationPlan:
    base = {
        "metric": "ctr",
        "baseline": 0.003,
        "target": 0.01,
        "measure_after_days": 28,
        "design": ExperimentDesign.PRE_POST,
    }
    return ValidationPlan(**{**base, **kw})


def recommendation(**kw: Any) -> Recommendation:
    base = {
        "id": "rec_1",
        "title": "Rewrite title",
        "description": "Rewrite title and meta description",
        "rationale": "Improve snippet relevance",
        "supporting_diagnosis_ids": ["dgn_1"],
        "affected_area": "snippets",
        "priority": Priority.P1,
        "expected_impact": "CTR up",
        "implementation_difficulty": Effort.S,
        "owner_team": "content",
        "acceptance_criteria": ["Title contains the main query"],
        "validation": validation_plan(),
        "confidence": 0.6,
        "confidence_method": ConfidenceMethod.EXPERT_JUDGMENT,
        "confidence_basis": "analyst review",
    }
    return Recommendation(**{**base, **kw})


def llm_call(**kw: Any) -> LLMCall:
    base = {
        "id": "llm_1",
        "provider": "none",
        "model": "none",
        "prompt_id": "p",
        "prompt_version": "1",
        "prompt_hash": "h",
        "input_ref": "file:///tmp/in.json",
        "started_at": T0,
        "run_id": RUN_ID,
    }
    return LLMCall(**{**base, **kw})


def arm(run_ids: list[str] | None = None) -> ArmSpec:
    return ArmSpec(description="arm", unit_selector="page", run_ids=run_ids or [])


def experiment(**kw: Any) -> Experiment:
    base = {
        "id": "exp_1",
        "project_id": "prj_1",
        "hypothesis": "Rewriting titles raises CTR",
        "design": ExperimentDesign.PRE_POST,
        "independent_variables": ["title"],
        "dependent_metrics": ["ctr"],
        "control": arm(),
        "treatments": [arm()],
        "unit_of_analysis": "page",
        "evaluation_protocol": "CTR +20% after 28 days",
        "preregistered_at": T0,
    }
    return Experiment(**{**base, **kw})


def experiment_result(**kw: Any) -> ExperimentResult:
    base = {"method": "pre/post difference", "conclusion": "effect observed", "effect_size": 0.004}
    return ExperimentResult(**{**base, **kw})


def workflow_state(**kw: Any) -> WorkflowState:
    base = {
        "run_id": RUN_ID,
        "project_id": "prj_1",
        "completed_steps": [StepRecord(step_name="normalize", status="completed", started_at=T0, finished_at=T1)],
        "pending_actions": [PendingAction(tool_name="gsc", reason="need data", arguments={"days": 28})],
        "errors": [ErrorRecord(step="x", message="boom", recoverable=True)],
    }
    return WorkflowState(**{**base, **kw})


def audit_report(**kw: Any) -> AuditReport:
    base = {
        "id": "rpt_1",
        "project_id": "prj_1@1",
        "run_ids": ["run_1@1"],
        "finding_ids": ["fnd_1@1"],
        "limitations": ["Synthetic data"],
        "audience": "technical",
        "language": "es",
        "provenance": provenance(),
        "content_hash": SHA,
        "generated_at": T1,
    }
    return AuditReport(**{**base, **kw})


def tool_spec() -> ToolSpec:
    return ToolSpec(name="gsc", version="1", description="d", input_schema={}, output_schema={}, side_effects=False)


def tool_result(**kw: Any) -> ToolResult:
    base = {
        "tool_name": "gsc",
        "tool_version": "1",
        "call_id": "c1",
        "status": "success",
        "started_at": T0,
        "finished_at": T1,
    }
    return ToolResult(**{**base, **kw})


def outcome() -> Outcome:
    return Outcome(observed_value=0.01, measured_at=T1, run_id=RUN_ID)


ENTITY_FACTORIES = {
    Project: project,
    Run: run,
    Source: source,
    Collection: collection,
    RawArtifact: raw_artifact,
    Evidence: evidence,
    Metric: metric,
    Page: page,
    SearchPerformance: search_performance,
    AnalyticsData: analytics,
    Entity: entity,
    AIVisibilityObservation: ai_visibility,
    Finding: finding,
    Diagnosis: diagnosis,
    Recommendation: recommendation,
    LLMCall: llm_call,
    Experiment: experiment,
    AuditReport: audit_report,
}
