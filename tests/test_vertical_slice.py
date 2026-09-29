"""Tests 7, 8d (assembler side), 8f, 8i, 9: vertical slice, storage revisions, report assembly."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

import factories as f
from agentic_seo.models import (
    Collection,
    Evidence,
    EvidenceLink,
    Experiment,
    Finding,
    RawArtifact,
    Recommendation,
    Run,
    SearchPerformance,
    Source,
    WorkflowState,
    new_id,
)
from agentic_seo.models.enums import (
    CausalClaimLevel,
    EvidenceNature,
    EvidencePolarity,
    ExperimentStatus,
    ProducerType,
    RecommendationStatus,
)
from agentic_seo.reports.assembler import ReportAssembler, ReportIntegrityError, build_audit_report
from agentic_seo.storage.filesystem import (
    FilesystemRepository,
    NotFoundError,
    RevisionConflictError,
    StorageError,
)

# -- Test 9: vertical slice end-to-end ------------------------------------------------


def test_slice_produces_expected_findings(slice_result):
    assert len(slice_result.rows) == 20
    assert len(slice_result.metrics) == 8  # 4 page/query pairs x (impressions, ctr)
    findings = slice_result.rule_result.findings
    urls = sorted(str(u) for f_ in findings for u in f_.affected_urls)
    assert urls == ["https://example.com/servicios/banos", "https://example.com/servicios/reformas"]
    for finding in findings:
        assert finding.code == "SEARCH.CTR_BELOW_EXPECTED"
        assert finding.category.value == "search"
        assert len(finding.evidence_ids) == 2


def test_slice_persists_everything_in_the_layout(slice_result):
    root = slice_result.repo.root
    assert (root / "objects" / "SearchPerformance").is_dir()
    assert len(list((root / "objects" / "Metric").glob("*.jsonl"))) == 8
    assert (root / "objects" / "AuditReport" / f"{slice_result.report.id}.jsonl").is_file()
    raw = list((root / "collections" / slice_result.collection.id / "raw").iterdir())
    assert [p.name for p in raw] == [f"{slice_result.raw_artifact.raw_hash}.csv"]
    assert not (root / "runs" / slice_result.run.id / "raw").exists()  # raw never lives under a run
    for model in (Source, Collection, RawArtifact):
        assert (root / "objects" / model.__name__).is_dir()
    assert slice_result.repo.load_state(slice_result.run.id) == slice_result.state
    assert isinstance(slice_result.repo.load_state(slice_result.run.id), WorkflowState)


def test_slice_run_is_closed_as_revision_2(slice_result):
    repo = slice_result.repo
    assert repo.get(Run, slice_result.run.id).status == "completed"
    assert repo.get(Run, slice_result.run.id, revision=1).status == "running"
    assert slice_result.report.run_ids == [f"{slice_result.run.id}@2"]


def test_rendered_json_report(slice_result):
    data = json.loads(slice_result.rendered_path.read_text(encoding="utf-8"))
    assert slice_result.rendered_path.parent.name == slice_result.project.id
    assert data["report"]["id"] == slice_result.report.id
    assert len(data["findings"]) == 2
    finding_id = slice_result.rule_result.findings[0].id
    assert data["lineage"][finding_id] == {
        "diagnosis_ids": [slice_result.diagnosis.id],
        "recommendation_ids": [slice_result.recommendation.id],
    }


# -- Test 8f: revisions ---------------------------------------------------------------


def test_put_rejects_out_of_sequence_revisions(tmp_path):
    repo = FilesystemRepository(tmp_path, "prj_1")
    rec = f.recommendation()
    repo.put(rec)
    with pytest.raises(RevisionConflictError):
        repo.put(rec)  # revision 1 again
    with pytest.raises(RevisionConflictError):
        repo.put(rec.new_revision().new_revision())  # skips revision 2
    repo.put(rec.new_revision(status=RecommendationStatus.ACCEPTED))
    assert repo.get(Recommendation, rec.id).status is RecommendationStatus.ACCEPTED
    assert repo.get(Recommendation, rec.id, revision=1).status is RecommendationStatus.PROPOSED
    with pytest.raises(NotFoundError):
        repo.get(Recommendation, rec.id, revision=3)
    with pytest.raises(NotFoundError):
        repo.get(Recommendation, "rec_missing")


def test_report_keeps_resolving_pinned_revision_after_entity_evolves(slice_result):
    repo = slice_result.repo
    rec = repo.get(Recommendation, slice_result.recommendation.id)
    repo.put(rec.new_revision(status=RecommendationStatus.SHIPPED))
    view = ReportAssembler(repo).assemble(slice_result.report)
    assert view.recommendations[0].status is RecommendationStatus.PROPOSED
    assert view.recommendations[0].revision == 1


# -- Test 7 and 8i: assembler integrity failures --------------------------------------


def _build(slice_result, **overrides):
    base = {
        "project_id": slice_result.project.id,
        "run_ids": [slice_result.run.id],
        "source_ids": [slice_result.source.id],
        "collection_ids": [slice_result.collection.id],
        "raw_artifact_ids": [slice_result.raw_artifact.id],
        "evidence_ids": [e.id for e in slice_result.rule_result.evidence],
        "finding_ids": [x.id for x in slice_result.rule_result.findings],
        "diagnosis_ids": [slice_result.diagnosis.id],
        "recommendation_ids": [slice_result.recommendation.id],
        "metric_ids": [m.id for m in slice_result.metrics],
        "limitations": ["test"],
        "audience": "technical",
        "language": "es",
    }
    base.update(overrides)
    return build_audit_report(slice_result.repo, **base)


def test_assembler_fails_on_unknown_id(slice_result):
    report = slice_result.report.model_copy(update={"finding_ids": [*slice_result.report.finding_ids, "fnd_nope@1"]})
    with pytest.raises(ReportIntegrityError, match="unresolvable reference Finding fnd_nope@1"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_assembler_fails_when_diagnosis_cites_excluded_finding(slice_result):
    first = slice_result.rule_result.findings[0]
    report = _build(slice_result, finding_ids=[first.id], evidence_ids=first.evidence_ids)
    with pytest.raises(ReportIntegrityError, match="cites finding"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_assembler_fails_on_content_hash_mismatch(slice_result):
    repo = slice_result.repo
    finding = slice_result.rule_result.findings[0]
    path = repo.root / "objects" / "Finding" / f"{finding.id}.jsonl"
    path.write_text(path.read_text(encoding="utf-8").replace('"medium"', '"high"'), encoding="utf-8")
    with pytest.raises(ReportIntegrityError, match="content_hash mismatch"):
        ReportAssembler(repo).assemble(slice_result.report)


def test_assembler_fails_when_cited_evidence_missing_from_manifest(slice_result):
    report = _build(slice_result, evidence_ids=[slice_result.rule_result.evidence[0].id])
    with pytest.raises(ReportIntegrityError, match="cites evidence"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_assembler_fails_when_object_belongs_to_other_run(slice_result):
    repo = slice_result.repo
    other_run = f.run(id=new_id("run"), project_id=slice_result.project.id)
    repo.put(other_run)
    stray = f.metric(id=new_id("met"), source_id=slice_result.source.id, provenance=f.provenance(other_run.id))
    repo.put(stray)
    report = _build(slice_result, metric_ids=[*(m.id for m in slice_result.metrics), stray.id])
    with pytest.raises(ReportIntegrityError, match="not included in the report"):
        ReportAssembler(repo).assemble(report)


# -- Test 8d (assembler side) and deferred Diagnosis/Evidence validators -------------


def _experiment_with_treatment(slice_result, preregistered_at, status=ExperimentStatus.DESIGNED):
    exp = f.experiment(
        id=new_id("exp"),
        project_id=slice_result.project.id,
        treatments=[f.arm([slice_result.run.id])],
        preregistered_at=preregistered_at,
        status=status,
    )
    slice_result.repo.put(exp)
    return exp


def test_assembler_rejects_preregistration_after_treatment_start(slice_result):
    late = slice_result.run.started_at + timedelta(hours=1)
    exp = _experiment_with_treatment(slice_result, late)
    report = _build(slice_result, experiment_ids=[exp.id])
    with pytest.raises(ReportIntegrityError, match="preregistered_at is not before"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_assembler_accepts_valid_preregistration(slice_result):
    early = slice_result.run.started_at - timedelta(days=1)
    exp = _experiment_with_treatment(slice_result, early)
    view = ReportAssembler(slice_result.repo).assemble(_build(slice_result, experiment_ids=[exp.id]))
    assert view.experiments[0].id == exp.id


def _confirmed_diagnosis(slice_result, experiment_id, evidence_id):
    dgn = f.diagnosis(
        id=new_id("dgn"),
        supporting_finding_ids=[x.id for x in slice_result.rule_result.findings],
        evidence=[EvidenceLink(evidence_id=evidence_id, polarity=EvidencePolarity.SUPPORTS)],
        causal_claim_level=CausalClaimLevel.CONFIRMED_CAUSE,
        experiment_ids=[experiment_id],
        producer_type=ProducerType.HUMAN,
    )
    slice_result.repo.put(dgn)
    return dgn


def test_assembler_rejects_confirmed_cause_without_completed_experiment(slice_result):
    exp = _experiment_with_treatment(slice_result, slice_result.run.started_at - timedelta(days=1))
    dgn = _confirmed_diagnosis(slice_result, exp.id, slice_result.rule_result.evidence[0].id)
    report = _build(slice_result, experiment_ids=[exp.id], diagnosis_ids=[slice_result.diagnosis.id, dgn.id])
    with pytest.raises(ReportIntegrityError) as err:
        ReportAssembler(slice_result.repo).assemble(report)
    assert any("without a completed experiment" in p for p in err.value.problems)
    assert any("without supporting experimental evidence" in p for p in err.value.problems)


def test_assembler_accepts_confirmed_cause_with_experimental_support(slice_result):
    exp = _experiment_with_treatment(
        slice_result, slice_result.run.started_at - timedelta(days=1), status=ExperimentStatus.COMPLETED
    )
    ev = f.evidence(
        id=new_id("evd"),
        nature=EvidenceNature.EXPERIMENTAL,
        origin=ProducerType.HUMAN,
        experiment_id=exp.id,
        source_id=slice_result.source.id,
        raw_artifact_id=slice_result.raw_artifact.id,
        provenance=slice_result.metrics[0].provenance,
    )
    slice_result.repo.put(ev)
    dgn = _confirmed_diagnosis(slice_result, exp.id, ev.id)
    report = _build(
        slice_result,
        experiment_ids=[exp.id],
        evidence_ids=[*(e.id for e in slice_result.rule_result.evidence), ev.id],
        diagnosis_ids=[slice_result.diagnosis.id, dgn.id],
    )
    view = ReportAssembler(slice_result.repo).assemble(report)
    assert {d.id for d in view.diagnoses} == {slice_result.diagnosis.id, dgn.id}


def test_assembler_rejects_evidence_pointing_to_unknown_experiment(slice_result):
    ev = f.evidence(
        id=new_id("evd"),
        nature=EvidenceNature.EXPERIMENTAL,
        experiment_id="exp_missing",
        source_id=slice_result.source.id,
        raw_artifact_id=slice_result.raw_artifact.id,
        provenance=slice_result.metrics[0].provenance,
    )
    slice_result.repo.put(ev)
    report = _build(slice_result, evidence_ids=[*(e.id for e in slice_result.rule_result.evidence), ev.id])
    with pytest.raises(ReportIntegrityError, match="unknown experiment exp_missing"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_repository_round_trips_every_entity_type(tmp_path):
    repo = FilesystemRepository(tmp_path, "prj_1")
    for model, factory in f.ENTITY_FACTORIES.items():
        if model is RawArtifact:
            # ADR-034: a RawArtifact only exists as bytes acquired under an acquiring Collection
            obj = repo.ingest_bytes(b"x", collection=repo.get(Collection, f.COLLECTION_ID), original_name="x.csv")
        else:
            obj = factory()
        repo.put(obj)
        if model is Collection:
            obj = obj.start()
            repo.put(obj)
        assert repo.get(model, obj.id) == obj
    assert repo.get_many(Finding, ["fnd_1"])[0].id == "fnd_1"
    assert repo.revisions(Evidence, "evd_1") == 1
    assert repo.revisions(SearchPerformance, "missing") == 0
    assert repo.get(Experiment, "exp_1").status is ExperimentStatus.DESIGNED


# -- ADR-033: raw belongs to a Collection; one Collection feeds several Runs ------------


def test_one_collection_feeds_several_runs_without_duplicating_raw(slice_result):
    from agentic_seo.analyzers.search_ctr import SearchCtrAnalyzer

    repo = slice_result.repo
    second_run = f.run(id=new_id("run"), project_id=slice_result.project.id)
    repo.put(second_run)
    metrics_b = SearchCtrAnalyzer().analyze(slice_result.rows, second_run)
    assert {m.provenance.run_id for m in metrics_b} == {second_run.id}
    assert {c for m in metrics_b for c in m.provenance.collection_ids} == {slice_result.collection.id}
    raw_dir = repo.root / "collections" / slice_result.collection.id / "raw"
    assert len(list(raw_dir.iterdir())) == 1


def test_assembler_fails_when_raw_artifact_missing_from_manifest(slice_result):
    report = _build(slice_result, raw_artifact_ids=[])
    with pytest.raises(ReportIntegrityError, match="cites raw artifact"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_assembler_fails_when_collection_missing_from_manifest(slice_result):
    report = _build(slice_result, collection_ids=[])
    with pytest.raises(ReportIntegrityError, match="cites collection"):
        ReportAssembler(slice_result.repo).assemble(report)


def test_ingest_rejects_collection_of_another_project(tmp_path):
    repo = FilesystemRepository(tmp_path, "prj_1")
    with pytest.raises(StorageError, match="belongs to project"):
        repo.ingest_file(tmp_path / "x.csv", collection=f.collection(project_id="prj_other"))
