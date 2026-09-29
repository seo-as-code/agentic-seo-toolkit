"""Build and resolve AuditReport manifests (spec §15, ADR-012, ADR-019, ADR-020, ADR-021).

- ``build_audit_report``: pins the latest revision of each referenced entity and computes
  ``content_hash``.
- ``ReportAssembler.assemble``: resolves every pinned reference, checks referential
  integrity and the deferred validators, and returns an ``AuditReportView``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agentic_seo.models import (
    Collection,
    Diagnosis,
    EntityModel,
    Evidence,
    Experiment,
    Finding,
    Metric,
    Project,
    Provenance,
    RawArtifact,
    Recommendation,
    Run,
    Source,
    TransformationStep,
    new_id,
    split_pinned_ref,
    utc_now,
)
from agentic_seo.models.collection import TERMINAL_STATUSES
from agentic_seo.models.enums import (
    CausalClaimLevel,
    EvidenceNature,
    EvidencePolarity,
    ExperimentStatus,
    ProducerType,
)
from agentic_seo.models.report import AuditReport
from agentic_seo.protocols import Repository

ASSEMBLER_ID = "reports.assembler"
ASSEMBLER_VERSION = "0.1.0"

MANIFEST_FIELDS: dict[str, type[EntityModel]] = {
    "run_ids": Run,
    "source_ids": Source,
    "collection_ids": Collection,
    "raw_artifact_ids": RawArtifact,
    "evidence_ids": Evidence,
    "finding_ids": Finding,
    "diagnosis_ids": Diagnosis,
    "recommendation_ids": Recommendation,
    "metric_ids": Metric,
    "experiment_ids": Experiment,
}


class ReportIntegrityError(Exception):
    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = list(problems)
        super().__init__("audit report integrity check failed:\n- " + "\n- ".join(self.problems))


class LineageEntry(BaseModel):
    """Inverse lineage for one finding: which diagnoses and recommendations depend on it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    diagnosis_ids: list[str] = Field(default_factory=list)
    recommendation_ids: list[str] = Field(default_factory=list)


class AuditReportView(BaseModel):
    """Read model with resolved objects. Exists only in the reports layer (spec §5)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    report: AuditReport
    project: Project
    runs: list[Run]
    sources: list[Source]
    collections: list[Collection]
    raw_artifacts: list[RawArtifact]
    evidence: list[Evidence]
    findings: list[Finding]
    diagnoses: list[Diagnosis]
    recommendations: list[Recommendation]
    metrics: list[Metric]
    experiments: list[Experiment]
    lineage: dict[str, LineageEntry]


def _canonical_json(obj: EntityModel) -> str:
    return json.dumps(obj.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_content_hash(objects: Iterable[EntityModel]) -> str:
    """sha256 over every referenced object in its pinned revision, order-independent."""
    lines = sorted(f"{type(o).__name__}:{o.ref}:{_canonical_json(o)}" for o in objects)
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def build_audit_report(
    repo: Repository,
    *,
    project_id: str,
    run_ids: Sequence[str],
    limitations: Sequence[str],
    audience: Literal["technical", "executive"],
    language: str,
    source_ids: Sequence[str] = (),
    collection_ids: Sequence[str] = (),
    raw_artifact_ids: Sequence[str] = (),
    evidence_ids: Sequence[str] = (),
    finding_ids: Sequence[str] = (),
    diagnosis_ids: Sequence[str] = (),
    recommendation_ids: Sequence[str] = (),
    metric_ids: Sequence[str] = (),
    experiment_ids: Sequence[str] = (),
) -> AuditReport:
    """Pin the latest revision of every referenced entity and hash them."""
    requested = {
        "run_ids": run_ids,
        "source_ids": source_ids,
        "collection_ids": collection_ids,
        "raw_artifact_ids": raw_artifact_ids,
        "evidence_ids": evidence_ids,
        "finding_ids": finding_ids,
        "diagnosis_ids": diagnosis_ids,
        "recommendation_ids": recommendation_ids,
        "metric_ids": metric_ids,
        "experiment_ids": experiment_ids,
    }
    project = repo.get(Project, project_id)
    resolved: list[EntityModel] = [project]
    pinned: dict[str, list[str]] = {}
    for field, ids in requested.items():
        objs = repo.get_many(MANIFEST_FIELDS[field], list(dict.fromkeys(ids)))
        resolved.extend(objs)
        pinned[field] = [o.ref for o in objs]

    # ADR-023: the manifest's provenance records its own assembly as a `reporter` step
    # whose inputs are the pinned references and whose input_hash is the content_hash.
    # The report is an analysis-level object: run_id is its primary run; every run it
    # covers is pinned in `run_ids` (ADR-026).
    report_id = new_id("rpt")
    content_hash = compute_content_hash(resolved)
    generated_at = utc_now()
    assembly = TransformationStep(
        step_id=new_id("step"),
        producer_type=ProducerType.REPORTER,
        producer_id=ASSEMBLER_ID,
        producer_version=ASSEMBLER_VERSION,
        input_ids=[project.ref, *(ref for refs in pinned.values() for ref in refs)],
        input_hash=content_hash,
        output_ids=[report_id],
        parameters={"audience": audience, "language": language},
        executed_at=generated_at,
    )
    provenance = Provenance(
        source_ids=list(dict.fromkeys(source_ids)),
        collection_ids=list(dict.fromkeys(collection_ids)),
        raw_artifact_ids=list(dict.fromkeys(raw_artifact_ids)),
        run_id=run_ids[0],
        steps=[assembly],
    )
    return AuditReport(
        id=report_id,
        project_id=project.ref,
        limitations=list(limitations),
        audience=audience,
        language=language,
        provenance=provenance,
        content_hash=content_hash,
        generated_at=generated_at,
        run_ids=pinned["run_ids"],
        source_ids=pinned["source_ids"],
        collection_ids=pinned["collection_ids"],
        raw_artifact_ids=pinned["raw_artifact_ids"],
        evidence_ids=pinned["evidence_ids"],
        finding_ids=pinned["finding_ids"],
        diagnosis_ids=pinned["diagnosis_ids"],
        recommendation_ids=pinned["recommendation_ids"],
        metric_ids=pinned["metric_ids"],
        experiment_ids=pinned["experiment_ids"],
    )


class ReportAssembler:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    def _resolve(self, model: type[EntityModel], ref: str, problems: list[str]) -> EntityModel | None:
        entity_id, revision = split_pinned_ref(ref)
        try:
            return self.repo.get(model, entity_id, revision=revision)
        except (KeyError, LookupError) as exc:
            problems.append(f"unresolvable reference {model.__name__} {ref}: {exc}")
            return None

    def assemble(self, report: AuditReport) -> AuditReportView:
        problems: list[str] = []

        project = self._resolve(Project, report.project_id, problems)
        resolved: dict[str, list[EntityModel]] = {}
        for field, model in MANIFEST_FIELDS.items():
            maybe = [self._resolve(model, ref, problems) for ref in getattr(report, field)]
            resolved[field] = [o for o in maybe if o is not None]
        if problems or project is None:
            raise ReportIntegrityError(problems)

        runs = [o for o in resolved["run_ids"] if isinstance(o, Run)]
        sources = [o for o in resolved["source_ids"] if isinstance(o, Source)]
        collections = [o for o in resolved["collection_ids"] if isinstance(o, Collection)]
        raw_artifacts = [o for o in resolved["raw_artifact_ids"] if isinstance(o, RawArtifact)]
        evidence = [o for o in resolved["evidence_ids"] if isinstance(o, Evidence)]
        findings = [o for o in resolved["finding_ids"] if isinstance(o, Finding)]
        diagnoses = [o for o in resolved["diagnosis_ids"] if isinstance(o, Diagnosis)]
        recommendations = [o for o in resolved["recommendation_ids"] if isinstance(o, Recommendation)]
        metrics = [o for o in resolved["metric_ids"] if isinstance(o, Metric)]
        experiments = [o for o in resolved["experiment_ids"] if isinstance(o, Experiment)]

        run_ids = {o.id for o in runs}
        source_ids = {o.id for o in sources}
        collections_by_id = {o.id: o for o in collections}
        raw_artifact_ids = {o.id for o in raw_artifacts}
        evidence_by_id = {o.id: o for o in evidence}
        finding_ids = {o.id for o in findings}
        diagnosis_ids = {o.id for o in diagnoses}
        metric_ids = {o.id for o in metrics}
        experiments_by_id = {o.id: o for o in experiments}

        def missing(kind: str, owner: str, cited: Iterable[str | None], included: Iterable[str]) -> None:
            included_set = set(included)
            for cid in cited:
                if cid is not None and cid not in included_set:
                    problems.append(f"{owner} cites {kind} {cid} not included in the report")

        for d in diagnoses:
            owner = f"Diagnosis {d.id}"
            missing("finding", owner, d.supporting_finding_ids, finding_ids)
            missing("evidence", owner, [link.evidence_id for link in d.evidence], evidence_by_id)
            missing("experiment", owner, d.experiment_ids, experiments_by_id)
        for r in recommendations:
            missing("diagnosis", f"Recommendation {r.id}", r.supporting_diagnosis_ids, diagnosis_ids)
        for f in findings:
            missing("evidence", f"Finding {f.id}", f.evidence_ids, evidence_by_id)
            missing("metric", f"Finding {f.id}", f.metric_ids, metric_ids)
        for e in evidence:
            missing("metric", f"Evidence {e.id}", [e.metric_id], metric_ids)
            missing("source", f"Evidence {e.id}", [e.source_id], source_ids)
            missing("raw artifact", f"Evidence {e.id}", [e.raw_artifact_id], raw_artifact_ids)
        for m in metrics:
            missing("source", f"Metric {m.id}", [m.source_id], source_ids)
        for c in collections:
            missing("source", f"Collection {c.id}", [c.source_id], source_ids)
        for raw in raw_artifacts:
            missing("collection", f"RawArtifact {raw.id}", [raw.collection_id], collections_by_id)
            owning_collection = collections_by_id.get(raw.collection_id)
            if owning_collection is not None and owning_collection.source_id != raw.source_id:
                problems.append(
                    f"RawArtifact {raw.id} source_id {raw.source_id} differs from "
                    f"its collection's {owning_collection.source_id}"
                )
            # ADR-034: a finished collection's raw_artifact_ids is the derived listing of its raws
            if (
                owning_collection is not None
                and owning_collection.status in TERMINAL_STATUSES
                and raw.id not in owning_collection.raw_artifact_ids
            ):
                problems.append(f"RawArtifact {raw.id} is not listed by its collection {owning_collection.id}")

        # Acquisition lineage (ADR-026): every provider, collection and raw artifact an included
        # analysis object rests on must be included in the manifest.
        analysis_objects: list[Evidence | Finding | Metric] = [*evidence, *findings, *metrics]
        for obj in analysis_objects:
            owner_name = f"{type(obj).__name__} {obj.id}"
            missing("source", owner_name, obj.provenance.source_ids, source_ids)
            missing("collection", owner_name, obj.provenance.collection_ids, collections_by_id)
            missing("raw artifact", owner_name, obj.provenance.raw_artifact_ids, raw_artifact_ids)
            obj_runs = {obj.provenance.run_id}
            if isinstance(obj, Finding):
                obj_runs.add(obj.run_id)
            for rid in obj_runs - run_ids:
                problems.append(f"{owner_name} belongs to run {rid} not included in the report")

        self._check_deferred(evidence, diagnoses, experiments, evidence_by_id, experiments_by_id, problems)

        all_objects: list[EntityModel] = [project]
        for objs in resolved.values():
            all_objects.extend(objs)
        if compute_content_hash(all_objects) != report.content_hash:
            problems.append("content_hash mismatch: referenced objects differ from those hashed at generation")

        if problems:
            raise ReportIntegrityError(problems)

        lineage: dict[str, LineageEntry] = {}
        for f in findings:
            dgn = [d.id for d in diagnoses if f.id in d.supporting_finding_ids]
            rec = [r.id for r in recommendations if set(dgn) & set(r.supporting_diagnosis_ids)]
            lineage[f.id] = LineageEntry(diagnosis_ids=dgn, recommendation_ids=rec)

        assert isinstance(project, Project)
        return AuditReportView(
            report=report,
            project=project,
            runs=runs,
            sources=sources,
            collections=collections,
            raw_artifacts=raw_artifacts,
            evidence=evidence,
            findings=findings,
            diagnoses=diagnoses,
            recommendations=recommendations,
            metrics=metrics,
            experiments=experiments,
            lineage=lineage,
        )

    def _check_deferred(
        self,
        evidence: list[Evidence],
        diagnoses: list[Diagnosis],
        experiments: list[Experiment],
        evidence_by_id: dict[str, Evidence],
        experiments_by_id: dict[str, Experiment],
        problems: list[str],
    ) -> None:
        """Validators that need resolution (ADR-020)."""
        for exp in experiments:
            for arm in exp.treatments:
                for rid in arm.run_ids:
                    try:
                        run = self.repo.get(Run, rid)
                    except (KeyError, LookupError):
                        problems.append(f"Experiment {exp.id} treatment references unknown run {rid}")
                        continue
                    if exp.preregistered_at >= run.started_at:
                        problems.append(
                            f"Experiment {exp.id} preregistered_at is not before treatment run {rid} started_at"
                        )

        for e in evidence:
            if e.experiment_id is None:
                continue
            try:
                self.repo.get(Experiment, e.experiment_id)
            except (KeyError, LookupError):
                problems.append(f"Evidence {e.id} references unknown experiment {e.experiment_id}")

        for d in diagnoses:
            if d.causal_claim_level is not CausalClaimLevel.CONFIRMED_CAUSE:
                continue
            completed = [
                eid
                for eid in d.experiment_ids
                if eid in experiments_by_id and experiments_by_id[eid].status is ExperimentStatus.COMPLETED
            ]
            if not completed:
                problems.append(f"Diagnosis {d.id} claims confirmed_cause without a completed experiment")
            experimental_support = [
                link
                for link in d.evidence
                if link.polarity is EvidencePolarity.SUPPORTS
                and link.evidence_id in evidence_by_id
                and evidence_by_id[link.evidence_id].nature is EvidenceNature.EXPERIMENTAL
            ]
            if not experimental_support:
                problems.append(f"Diagnosis {d.id} claims confirmed_cause without supporting experimental evidence")
