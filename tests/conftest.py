"""Runs the offline vertical slice (spec §22) once per test that needs it."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest

from agentic_seo import __version__
from agentic_seo.analyzers.search_ctr import SearchCtrAnalyzer
from agentic_seo.models import (
    Collection,
    Diagnosis,
    EvidenceLink,
    ImportCatalogRef,
    ImportMetadataEnvelope,
    Metric,
    Period,
    Project,
    RawArtifact,
    Recommendation,
    Run,
    SearchPerformance,
    Source,
    StepRecord,
    ValidationPlan,
    WorkflowState,
    new_id,
    utc_now,
)
from agentic_seo.models.enums import (
    AcquisitionOutcome,
    CausalClaimLevel,
    CollectionMode,
    CollectionStatus,
    ConfidenceMethod,
    Effort,
    EvidencePolarity,
    ExperimentDesign,
    Priority,
    ProducerType,
    SourceType,
)
from agentic_seo.models.report import AuditReport
from agentic_seo.normalizers.gsc_csv import GscCsvNormalizer
from agentic_seo.protocols import RuleResult
from agentic_seo.reports.assembler import AuditReportView, ReportAssembler, build_audit_report
from agentic_seo.reports.json_report import JsonReporter, write_rendered
from agentic_seo.rules import params_from_config
from agentic_seo.rules.ctr_opportunity import CtrOpportunityRule
from agentic_seo.settings import Settings, load_settings
from agentic_seo.storage.filesystem import FilesystemRepository

FIXTURE = Path(__file__).parent / "fixtures" / "gsc_sample.csv"


# -- T-17 (ADR-035): the suite never touches the real network ------------------------------


class NetworkDisabledError(RuntimeError):
    """Raised on any socket connection or DNS lookup during tests. Deliberately not an OSError,
    so transports cannot mistake it for a transport failure and hide it."""


def _no_network(*args, **kwargs):
    raise NetworkDisabledError("network access is disabled in tests (T-17); use FakeTransport")


@pytest.fixture(autouse=True)
def _block_network(request, monkeypatch):
    if request.node.get_closest_marker("network") is not None:
        return  # opt-in real-network integration test (skipped unless explicitly enabled)
    import socket

    monkeypatch.setattr(socket.socket, "connect", _no_network)
    monkeypatch.setattr(socket.socket, "connect_ex", _no_network)
    monkeypatch.setattr(socket, "create_connection", _no_network)
    monkeypatch.setattr(socket, "getaddrinfo", _no_network)


@dataclass
class SliceResult:
    settings: Settings
    repo: FilesystemRepository
    project: Project
    run: Run
    source: Source
    collection: Collection
    raw_artifact: RawArtifact
    rows: list[SearchPerformance]
    metrics: list[Metric]
    rule_result: RuleResult
    diagnosis: Diagnosis
    recommendation: Recommendation
    state: WorkflowState
    report: AuditReport
    view: AuditReportView
    rendered_path: Path


def run_vertical_slice(tmp_path: Path) -> SliceResult:
    settings = load_settings(env_file=None)
    storage_path = tmp_path / "data"
    output_path = tmp_path / "output"

    project = Project(
        id=new_id("prj"),
        name="Synthetic project",
        domain="example.com",
        countries=["esp"],
        languages=["es"],
        confidentiality="anonymized",
    )
    repo = FilesystemRepository(storage_path, project.id)
    repo.put(project)

    run = Run(
        id=new_id("run"),
        project_id=project.id,
        started_at=utc_now(),
        period=Period(start=date(2026, 9, 1), end=date(2026, 9, 5)),
        config_snapshot_hash=settings.snapshot_hash(),
        code_version=__version__,
        tool_versions={"agentic_seo": __version__},
    )
    repo.put(run)

    # 1. acquisition: provider (Source) -> Collection -> RawArtifact under collections/<id>/raw/
    source = Source(
        id="fixture",
        name="Synthetic fixture (GSC performance CSV format)",
        source_type=SourceType.FIXTURE,
    )
    repo.put(source)
    collection = Collection(
        id=new_id("col"),
        project_id=project.id,
        source_id=source.id,
        capability_id="search.performance",
        mode=CollectionMode.IMPORT_EXPORT,
        requested_at=utc_now(),
        request={"file": FIXTURE.name},
        import_metadata=ImportMetadataEnvelope(
            catalog=ImportCatalogRef(catalog_id="fixture.performance_csv", version="1")
        ),
    )
    repo.put(collection)  # revision 1: requested
    collection = collection.start()
    repo.put(collection)  # revision 2: acquiring
    raw_artifact = repo.ingest_file(FIXTURE, collection=collection, content_type="text/csv")
    repo.put(raw_artifact)
    collection = collection.record_attempt(AcquisitionOutcome.OK)
    repo.put(collection)  # revision 3: attempt recorded
    collection = collection.add_raw_artifacts([raw_artifact.id])
    repo.put(collection)  # revision 4: raw listed
    collection = collection.finish(CollectionStatus.COMPLETE)
    repo.put(collection)  # revision 5: complete

    # 2. normalize
    rows = GscCsvNormalizer().normalize(raw_artifact)
    for row in rows:
        repo.put(row)

    # 3. analyze
    metrics = SearchCtrAnalyzer().analyze(rows, run)
    for metric in metrics:
        repo.put(metric)

    # 4. rule (thresholds from config)
    rule = CtrOpportunityRule()
    rule_result = rule.evaluate(metrics, params_from_config(rule, settings.rules), run)
    for evidence in rule_result.evidence:
        repo.put(evidence)
    for finding in rule_result.findings:
        repo.put(finding)

    # 5. close the run: new revision
    run = run.new_revision(status="completed", finished_at=utc_now())
    repo.put(run)

    # 6. diagnosis + recommendation built by hand (not generated in Phase 0)
    diagnosis = Diagnosis(
        id=new_id("dgn"),
        statement="Snippets of these pages do not match the intent of their main queries.",
        supporting_finding_ids=[f.id for f in rule_result.findings],
        evidence=[EvidenceLink(evidence_id=e.id, polarity=EvidencePolarity.SUPPORTS) for e in rule_result.evidence],
        causal_hypothesis="Titles are generic; the query intent is transactional.",
        causal_claim_level=CausalClaimLevel.PLAUSIBLE_CAUSE,
        alternative_hypotheses=["SERP features push organic results down"],
        impact="Clicks lost on pages with high impressions.",
        confidence=0.5,
        confidence_method=ConfidenceMethod.EXPERT_JUDGMENT,
        confidence_basis="Analyst review of synthetic fixture; no experiment run.",
        producer_type=ProducerType.HUMAN,
    )
    repo.put(diagnosis)
    recommendation = Recommendation(
        id=new_id("rec"),
        title="Rewrite titles and meta descriptions for affected pages",
        description="Align title and meta description with the transactional intent of the main query.",
        rationale="Diagnosis points at a snippet/intent mismatch.",
        supporting_diagnosis_ids=[diagnosis.id],
        affected_area="snippets",
        affected_urls=sorted({str(u) for f in rule_result.findings for u in f.affected_urls}),
        priority=Priority.P1,
        expected_impact="CTR above the configured threshold on affected page/query pairs.",
        target_metric="ctr",
        implementation_difficulty=Effort.S,
        owner_team="content",
        acceptance_criteria=["Title includes the main query", "Meta description states price/CTA"],
        validation=ValidationPlan(
            metric="ctr", baseline=0.005, target=0.01, measure_after_days=28, design=ExperimentDesign.PRE_POST
        ),
        confidence=0.6,
        confidence_method=ConfidenceMethod.EXPERT_JUDGMENT,
        confidence_basis="Common remediation for this diagnosis; not yet validated.",
    )
    repo.put(recommendation)

    state = WorkflowState(
        run_id=run.id,
        project_id=project.id,
        available_collection_ids=[collection.id],
        completed_steps=[
            StepRecord(step_name=s, status="completed") for s in ("ingest", "normalize", "analyze", "rule")
        ],
        finding_ids=[f.id for f in rule_result.findings],
        diagnosis_ids=[diagnosis.id],
        recommendation_ids=[recommendation.id],
    )
    repo.save_state(state)

    # 7. manifest (pinned refs + content_hash) → assembler → JSON
    report = build_audit_report(
        repo,
        project_id=project.id,
        run_ids=[run.id],
        source_ids=[source.id],
        collection_ids=[collection.id],
        raw_artifact_ids=[raw_artifact.id],
        evidence_ids=[e.id for e in rule_result.evidence],
        finding_ids=[f.id for f in rule_result.findings],
        diagnosis_ids=[diagnosis.id],
        recommendation_ids=[recommendation.id],
        metric_ids=[m.id for m in metrics],
        limitations=["Synthetic fixture data; not a real audit.", "Diagnosis and recommendation written by hand."],
        audience="technical",
        language="es",
    )
    repo.put(report)
    view = ReportAssembler(repo).assemble(report)
    rendered_path = write_rendered(
        JsonReporter().render(view),
        output_path=output_path,
        project_id=project.id,
        report_id=report.id,
        suffix="json",
    )

    return SliceResult(
        settings=settings,
        repo=repo,
        project=project,
        run=run,
        source=source,
        collection=collection,
        raw_artifact=raw_artifact,
        rows=rows,
        metrics=metrics,
        rule_result=rule_result,
        diagnosis=diagnosis,
        recommendation=recommendation,
        state=state,
        report=report,
        view=view,
        rendered_path=rendered_path,
    )


@pytest.fixture
def slice_result(tmp_path: Path) -> SliceResult:
    return run_vertical_slice(tmp_path)
