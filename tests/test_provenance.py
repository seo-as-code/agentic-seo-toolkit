"""Tests 8 and 8g: provenance through the vertical slice (spec §8, ADR-018, ADR-026, ADR-033)."""

from __future__ import annotations

import hashlib

import pytest

import factories as f
from agentic_seo.models import Collection, Evidence, RawArtifact, Source, compose_provenance
from agentic_seo.models.enums import ProducerType
from agentic_seo.storage.filesystem import FilesystemRepository
from conftest import FIXTURE


def test_finding_traces_back_to_raw_hash(slice_result):
    """Finding -> Evidence -> RawArtifact -> Collection -> Source (provider)."""
    repo = slice_result.repo
    finding = slice_result.rule_result.findings[0]
    evidence = repo.get(Evidence, finding.evidence_ids[0])
    (raw_id,) = evidence.provenance.raw_artifact_ids
    raw = repo.get(RawArtifact, raw_id)
    collection = repo.get(Collection, raw.collection_id)
    source = repo.get(Source, collection.source_id)
    raw_bytes = FilesystemRepository.raw_path(raw).read_bytes()
    assert hashlib.sha256(raw_bytes).hexdigest() == raw.raw_hash
    assert raw_bytes == FIXTURE.read_bytes()
    assert finding.provenance.steps[0].input_hash == raw.raw_hash
    assert evidence.source_id == raw.source_id == collection.source_id == source.id == "fixture"
    assert evidence.provenance.collection_ids == [collection.id]


def test_source_id_means_provider_everywhere(slice_result):
    provider = slice_result.source.id
    assert slice_result.collection.source_id == provider
    assert slice_result.raw_artifact.source_id == provider
    assert {r.source_id for r in slice_result.rows} == {provider}
    assert {m.source_id for m in slice_result.metrics} == {provider}
    assert {e.source_id for e in slice_result.rule_result.evidence} == {provider}
    assert {r.raw_artifact_id for r in slice_result.rows} == {slice_result.raw_artifact.id}


def test_acquisition_objects_carry_no_run(slice_result):
    assert slice_result.raw_artifact.provenance.run_id is None
    assert all(r.provenance.run_id is None for r in slice_result.rows)
    assert all(m.provenance.run_id == slice_result.run.id for m in slice_result.metrics)


def test_finding_provenance_contains_all_four_layers_in_order(slice_result):
    finding = slice_result.rule_result.findings[0]
    kinds = [s.producer_type for s in finding.provenance.steps]
    assert kinds == [ProducerType.COLLECTOR, ProducerType.NORMALIZER, ProducerType.ANALYZER, ProducerType.RULE]
    producers = [s.producer_id for s in finding.provenance.steps]
    assert producers == ["fixture", "normalizers.gsc_csv", "analyzers.search_ctr", "rules.ctr_opportunity"]
    assert finding.provenance.run_id == slice_result.run.id
    assert finding.provenance.source_ids == [slice_result.source.id]
    assert finding.provenance.collection_ids == [slice_result.collection.id]
    assert finding.provenance.raw_artifact_ids == [slice_result.raw_artifact.id]


def test_rule_step_records_thresholds_and_inputs(slice_result):
    finding = slice_result.rule_result.findings[0]
    rule_step = finding.provenance.steps[-1]
    assert rule_step.parameters == {"min_impressions": 1000, "max_ctr": 0.01}
    assert set(rule_step.input_ids) == set(finding.metric_ids)
    assert finding.id in rule_step.output_ids


def test_every_layer_output_has_growing_provenance(slice_result):
    assert len(slice_result.raw_artifact.provenance.steps) == 1
    assert all(len(r.provenance.steps) == 2 for r in slice_result.rows)
    assert all(len(m.provenance.steps) == 3 for m in slice_result.metrics)
    assert all(len(e.provenance.steps) == 4 for e in slice_result.rule_result.evidence)


def test_compose_provenance_rejects_mixed_runs():
    with pytest.raises(ValueError, match="across runs"):
        compose_provenance([f.provenance("run_a"), f.provenance("run_b")], f.step(step_id="step_x"))


def test_compose_provenance_deduplicates_steps():
    prov = compose_provenance([f.provenance(), f.provenance()], f.step(ProducerType.ANALYZER, "step_2"))
    assert [s.step_id for s in prov.steps] == ["step_1", "step_2"]


# -- OI-001 / ADR-023: report assembly is an explicit reporter step -------------------


def test_report_provenance_records_assembly_step(slice_result):
    report = slice_result.report
    steps = report.provenance.steps
    assert len(steps) == 1
    assembly = steps[0]
    assert assembly.producer_type is ProducerType.REPORTER
    assert assembly.producer_id == "reports.assembler"
    assert assembly.input_hash == report.content_hash
    assert assembly.output_ids == [report.id]
    assert assembly.executed_at == report.generated_at
    assert assembly.parameters == {"audience": "technical", "language": "es"}
    pinned = [
        report.project_id,
        *report.run_ids,
        *report.source_ids,
        *report.collection_ids,
        *report.raw_artifact_ids,
        *report.evidence_ids,
        *report.finding_ids,
        *report.diagnosis_ids,
        *report.recommendation_ids,
        *report.metric_ids,
        *report.experiment_ids,
    ]
    assert sorted(assembly.input_ids) == sorted(pinned)
    assert report.provenance.source_ids == [slice_result.source.id]
    assert report.provenance.collection_ids == [slice_result.collection.id]
    assert report.provenance.raw_artifact_ids == [slice_result.raw_artifact.id]
    assert report.provenance.run_id == slice_result.run.id  # primary run; all runs pinned in run_ids


def test_reporter_does_not_produce_evidence():
    with pytest.raises(ValueError, match="does not produce evidence"):
        f.evidence(origin=ProducerType.REPORTER)
