"""Tests 1, 2, 6, 8c, 8d (model side), 8h (spec §21)."""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

import factories as f
from agentic_seo.models import (
    AuditReport,
    EvidenceLink,
    Finding,
    Period,
    SearchPerformance,
    WorkflowState,
    compose_provenance,
)
from agentic_seo.models.enums import (
    CausalClaimLevel,
    ConfidenceMethod,
    EvidenceNature,
    EvidencePolarity,
    ExperimentStatus,
    ProducerType,
    RecommendationStatus,
)
from agentic_seo.protocols import RuleResult
from agentic_seo.rules.ctr_opportunity import CtrOpportunityParams

# -- Test 1: every model instantiates with valid data ---------------------------------


@pytest.mark.parametrize("factory", list(f.ENTITY_FACTORIES.values()), ids=lambda fn: fn.__name__)
def test_entities_instantiate(factory):
    obj = factory()
    assert obj.id
    assert obj.revision == 1
    assert obj.schema_version


def test_value_objects_and_state_instantiate():
    objs = (
        f.period(),
        f.provenance(),
        f.step(),
        f.validation_plan(),
        f.outcome(),
        f.arm(),
        f.experiment_result(),
        f.tool_spec(),
        f.tool_result(),
        f.workflow_state(),
    )
    for obj in objs:
        assert obj.schema_version


def test_datetimes_are_normalised_to_utc():
    local = datetime.fromisoformat("2026-09-01T10:00:00+02:00")
    run = f.run(started_at=local)
    assert run.started_at.utcoffset().total_seconds() == 0
    assert run.started_at.hour == 8


def test_entities_are_immutable():
    finding = f.finding()
    with pytest.raises(ValidationError):
        finding.title = "changed"


# -- Test 2: validation rejects invalid structures ------------------------------------


@pytest.mark.parametrize(
    ("factory", "changes"),
    [
        (f.project, {"unexpected": 1}),  # extra field
        (f.project, {"languages": ["spa"]}),  # not ISO 639-1
        (f.run, {"started_at": datetime(2026, 9, 1, 8, 0)}),  # naive datetime
        (f.run, {"status": "completed"}),  # completed without finished_at
        (f.source, {"id": "Not A Slug"}),  # provider ids are catalogue slugs
        (f.source, {"raw_hash": "a" * 64}),  # raw fields no longer belong to Source
        (f.raw_artifact, {"raw_hash": "nothex"}),
        (f.raw_artifact, {"provenance": f.provenance()}),  # raw must not carry a run
        (f.raw_artifact, {"collection_id": "col_other"}),  # provenance must include its collection
        (f.search_performance, {"provenance": f.provenance()}),  # acquisition data carries no run
        (f.analytics, {"provenance": f.provenance()}),
        (f.metric, {"provenance": f.acquisition_provenance()}),  # analysis object needs a run
        (f.evidence, {"provenance": f.acquisition_provenance()}),
        (f.finding, {"run_id": "run_other"}),  # finding run must match its provenance run
        (f.search_performance, {"clicks": 200}),  # clicks > impressions
        (f.search_performance, {"ctr": 1.5}),
        (f.search_performance, {"ctr": 0.5}),  # inconsistent with clicks/impressions
        (f.search_performance, {"position": 0.5}),
        (f.search_performance, {"date": None}),  # neither date nor period
        (f.finding, {"evidence_ids": []}),  # Finding without evidence
        (f.finding, {"rule_id": None}),  # rule finding without rule_id
        (f.finding, {"confidence": 1.2}),
        (f.diagnosis, {"supporting_finding_ids": []}),
        (f.diagnosis, {"producer_type": ProducerType.LLM}),  # llm without llm_call_id
        (f.recommendation, {"acceptance_criteria": []}),
        (f.recommendation, {"supporting_diagnosis_ids": []}),
        (f.ai_visibility, {"repetition_index": 4}),
        (f.audit_report, {"finding_ids": ["fnd_1"]}),  # not pinned
        (f.audit_report, {"limitations": []}),
        (f.tool_result, {"status": "error"}),  # error without message
    ],
)
def test_invalid_structures_rejected(factory, changes):
    with pytest.raises(ValidationError):
        factory(**changes)


def test_period_order():
    with pytest.raises(ValidationError):
        Period(start="2026-09-05", end="2026-09-01")


def test_ctr_tolerance_is_overridable_via_context():
    data = f.search_performance().model_dump()
    data["ctr"] = 0.03  # clicks/impressions = 0.01, off by 0.02
    with pytest.raises(ValidationError):
        SearchPerformance.model_validate(data)
    assert SearchPerformance.model_validate(data, context={"ctr_tolerance": 0.05}).ctr == 0.03


def test_confirmed_cause_requires_experiment_and_supporting_evidence():
    supports = [EvidenceLink(evidence_id="evd_1", polarity=EvidencePolarity.SUPPORTS)]
    with pytest.raises(ValidationError):
        f.diagnosis(causal_claim_level=CausalClaimLevel.CONFIRMED_CAUSE, evidence=supports)
    with pytest.raises(ValidationError):
        f.diagnosis(causal_claim_level=CausalClaimLevel.CONFIRMED_CAUSE, experiment_ids=["exp_1"], evidence=[])
    ok = f.diagnosis(causal_claim_level=CausalClaimLevel.CONFIRMED_CAUSE, experiment_ids=["exp_1"], evidence=supports)
    assert ok.causal_claim_level is CausalClaimLevel.CONFIRMED_CAUSE


def test_contradicting_evidence_requires_alternative_hypothesis():
    links = [EvidenceLink(evidence_id="evd_1", polarity=EvidencePolarity.CONTRADICTS)]
    with pytest.raises(ValidationError):
        f.diagnosis(evidence=links)
    assert f.diagnosis(evidence=links, alternative_hypotheses=["seasonality"]).alternative_hypotheses


# -- Test 8c: confidence semantics and evidence nature/origin -------------------------


@pytest.mark.parametrize("factory", [f.finding, f.diagnosis, f.recommendation])
def test_llm_self_reported_is_not_a_confidence_method(factory):
    with pytest.raises(ValidationError, match="llm_self_reported"):
        factory(confidence_method=ConfidenceMethod.LLM_SELF_REPORTED)


@pytest.mark.parametrize("factory", [f.finding, f.diagnosis, f.recommendation])
def test_calibrated_is_not_allowed_in_phase_0(factory):
    with pytest.raises(ValidationError, match="calibrated"):
        factory(confidence_method=ConfidenceMethod.CALIBRATED)


def test_deterministic_only_on_rule_findings():
    with pytest.raises(ValidationError, match="deterministic"):
        f.diagnosis(confidence_method=ConfidenceMethod.DETERMINISTIC)
    with pytest.raises(ValidationError, match="deterministic"):
        f.recommendation(confidence_method=ConfidenceMethod.DETERMINISTIC)
    with pytest.raises(ValidationError, match="deterministic"):
        f.finding(producer_type=ProducerType.HUMAN, confidence_method=ConfidenceMethod.DETERMINISTIC)
    assert f.finding().confidence_method is ConfidenceMethod.DETERMINISTIC


def test_diagnosis_confidence_one_only_for_confirmed_cause():
    with pytest.raises(ValidationError):
        f.diagnosis(confidence=1.0)


@pytest.mark.parametrize("origin", [ProducerType.LLM, ProducerType.AGENT, ProducerType.REPORTER])
def test_llm_and_agents_do_not_produce_evidence(origin):
    with pytest.raises(ValidationError, match="does not produce evidence"):
        f.evidence(origin=origin)


def test_experimental_evidence_requires_experiment_id():
    with pytest.raises(ValidationError, match="experiment_id"):
        f.evidence(nature=EvidenceNature.EXPERIMENTAL)
    assert f.evidence(nature=EvidenceNature.EXPERIMENTAL, experiment_id="exp_1").experiment_id == "exp_1"


def test_experiment_result_confidence_only_statistical():
    with pytest.raises(ValidationError):
        f.experiment_result(confidence=0.9, confidence_method=ConfidenceMethod.HEURISTIC)
    assert f.experiment_result(confidence=0.9, confidence_method=ConfidenceMethod.STATISTICAL).confidence == 0.9


# -- Test 8d (model side) --------------------------------------------------------------


def test_experiment_result_rejected_while_designed():
    with pytest.raises(ValidationError, match="result"):
        f.experiment(result=f.experiment_result())
    done = f.experiment(status=ExperimentStatus.COMPLETED, result=f.experiment_result())
    assert done.result is not None


# -- Revisions (ADR-019) at model level -----------------------------------------------


def test_new_revision_changes_state_and_keeps_id():
    rec = f.recommendation()
    accepted = rec.new_revision(status=RecommendationStatus.ACCEPTED)
    assert (accepted.id, accepted.revision, accepted.status) == (rec.id, 2, RecommendationStatus.ACCEPTED)
    assert rec.status is RecommendationStatus.PROPOSED
    assert accepted.ref == f"{rec.id}@2"


def test_new_revision_is_revalidated():
    with pytest.raises(ValidationError):
        f.run().new_revision(status="completed")  # finished_at missing


# -- Test 6: JSON round-trips ---------------------------------------------------------


def test_workflow_state_round_trip():
    state = f.workflow_state()
    state.finding_ids.append("fnd_1")
    payload = state.model_dump_json()
    restored = WorkflowState.model_validate_json(payload)
    assert restored == state
    assert restored.model_dump_json() == payload


def test_audit_report_round_trip():
    report = f.audit_report()
    payload = report.model_dump_json()
    restored = AuditReport.model_validate_json(payload)
    assert restored == report
    assert restored.model_dump_json() == payload


# -- Test 8h: RuleResult and RuleParams ------------------------------------------------


def test_rule_result_requires_evidence_closure():
    with pytest.raises(ValidationError, match=r"not in RuleResult\.evidence"):
        RuleResult(findings=[f.finding()], evidence=[])
    assert RuleResult(findings=[f.finding()], evidence=[f.evidence()]).findings


@pytest.mark.parametrize(
    "params",
    [
        {"min_impressions": 1000, "max_ctr": 0.01, "extra": 1},
        {"min_impressions": "many", "max_ctr": 0.01},
        {"min_impressions": 1000, "max_ctr": 2},
        {"min_impressions": 1000},
    ],
)
def test_invalid_rule_params_rejected(params):
    with pytest.raises(ValidationError):
        CtrOpportunityParams.model_validate(params)


def test_finding_code_is_not_validated_by_the_model():
    # spec §33.6: the catalogue is enforced by rules, not by Finding.
    assert isinstance(f.finding(code="ANY.CODE"), Finding)


# -- ADR-026 / ADR-033: acquisition vs analysis provenance ------------------------------


def test_compose_acquisition_then_analysis_provenance():
    acquired = f.acquisition_provenance()
    analysed = compose_provenance([acquired], f.step(ProducerType.ANALYZER, "step_2"), run_id="run_9")
    assert analysed.run_id == "run_9"
    assert analysed.collection_ids == ["col_1"]
    assert analysed.raw_artifact_ids == ["raw_1"]
    assert compose_provenance([acquired], f.step(ProducerType.NORMALIZER, "step_3")).run_id is None


def test_compose_rejects_mismatched_run():
    with pytest.raises(ValueError, match="belong to run"):
        compose_provenance([f.provenance("run_a")], f.step(ProducerType.RULE, "step_4"), run_id="run_b")
