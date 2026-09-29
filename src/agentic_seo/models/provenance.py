"""Provenance and lineage (spec §8, ADR-005, ADR-014, ADR-018)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from pydantic import BaseModel, Field, JsonValue, model_validator

from agentic_seo.models.base import EntityModel, UtcDatetime, ValueObject
from agentic_seo.models.enums import EvidenceNature, EvidencePolarity, ProducerType


class TransformationStep(ValueObject):
    step_id: str = Field(min_length=1)
    producer_type: ProducerType
    producer_id: str = Field(min_length=1)
    producer_version: str = Field(min_length=1)
    input_ids: list[str] = Field(default_factory=list)
    input_hash: str | None = None
    output_ids: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)
    executed_at: UtcDatetime


class Provenance(ValueObject):
    """Where an object comes from (ADR-005, ADR-026, ADR-033).

    - ``source_ids``: providers (``Source.id``) the object's data comes from.
    - ``collection_ids``: acquisitions (``Collection.id``) involved.
    - ``raw_artifact_ids``: physical artifacts (``RawArtifact.id``) involved.
    - ``run_id``: the analysis run. ``None`` for acquisition objects (RawArtifact and
      normalized data), which belong to a Collection, not to a Run.
    """

    source_ids: list[str] = Field(default_factory=list)
    collection_ids: list[str] = Field(default_factory=list)
    raw_artifact_ids: list[str] = Field(default_factory=list)
    run_id: str | None = Field(default=None, min_length=1)
    steps: list[TransformationStep] = Field(default_factory=list)


def _union(target: list[str], values: Iterable[str]) -> None:
    for value in values:
        if value not in target:
            target.append(value)


def compose_provenance(
    inputs: Iterable[Provenance], step: TransformationStep, *, run_id: str | None = None
) -> Provenance:
    """Union of the inputs' provenance + this layer's step (ADR-018, ADR-026).

    ``source_ids``, ``collection_ids`` and ``raw_artifact_ids`` are unioned; ``steps`` are
    de-duplicated by ``step_id``, preserving first-seen order.

    ``run_id``: inputs may be acquisition objects (``run_id=None``) or analysis objects of
    at most one run. Passing ``run_id`` marks the output as an analysis object of that run;
    it must agree with any input run.
    """
    inputs = list(inputs)
    if not inputs:
        raise ValueError("compose_provenance requires at least one input provenance")
    input_runs = {p.run_id for p in inputs if p.run_id is not None}
    if len(input_runs) > 1:
        raise ValueError(f"cannot compose provenance across runs: {sorted(input_runs)}")
    if run_id is not None and input_runs and input_runs != {run_id}:
        raise ValueError(f"inputs belong to run {input_runs.pop()!r}, not {run_id!r}")
    result_run = run_id if run_id is not None else (input_runs.pop() if input_runs else None)

    source_ids: list[str] = []
    collection_ids: list[str] = []
    raw_artifact_ids: list[str] = []
    steps: list[TransformationStep] = []
    seen_steps: set[str] = set()
    for prov in inputs:
        _union(source_ids, prov.source_ids)
        _union(collection_ids, prov.collection_ids)
        _union(raw_artifact_ids, prov.raw_artifact_ids)
        for existing in prov.steps:
            if existing.step_id not in seen_steps:
                seen_steps.add(existing.step_id)
                steps.append(existing)
    if step.step_id in seen_steps:
        raise ValueError(f"step {step.step_id!r} already present in input provenance")
    steps.append(step)
    return Provenance(
        source_ids=source_ids,
        collection_ids=collection_ids,
        raw_artifact_ids=raw_artifact_ids,
        run_id=result_run,
        steps=steps,
    )


EXECUTION_METADATA: dict[type[BaseModel], frozenset[str]] = {TransformationStep: frozenset({"executed_at"})}
"""Fields that record *when* something ran, not *what* it produced (ADR-036 I-12, ADR-037).

They are the only fields excluded from semantic equality. Nothing else in provenance is
excluded: step ids, producers, versions, inputs, outputs and parameters all count.
"""


def semantic_view(value: Any) -> Any:
    """Comparable view of a model tree without execution metadata (ADR-037).

    Models become ``(type name, {field: view})``; lists and dicts are walked; everything else is
    returned as is. Only the fields listed in ``EXECUTION_METADATA`` are dropped.
    """
    if isinstance(value, BaseModel):
        excluded = EXECUTION_METADATA.get(type(value), frozenset())
        fields = {
            name: semantic_view(getattr(value, name)) for name in type(value).model_fields if name not in excluded
        }
        return (type(value).__name__, fields)
    if isinstance(value, list | tuple):
        return [semantic_view(item) for item in value]
    if isinstance(value, dict):
        return {key: semantic_view(item) for key, item in value.items()}
    return value


def semantically_equal(a: BaseModel, b: BaseModel) -> bool:
    """True if ``a`` and ``b`` differ at most in execution metadata (ADR-037)."""
    return bool(semantic_view(a) == semantic_view(b))


_EVIDENCE_ORIGINS = {
    ProducerType.COLLECTOR,
    ProducerType.NORMALIZER,
    ProducerType.ANALYZER,
    ProducerType.RULE,
    ProducerType.HUMAN,
}


class Evidence(EntityModel):
    """A pointer to observed/derived data. Never produced by an LLM or agent (ADR-014)."""

    nature: EvidenceNature
    origin: ProducerType
    source_id: str = Field(min_length=1)  # provider (Source.id)
    raw_artifact_id: str | None = None  # the concrete raw artifact, when the evidence points into one
    experiment_id: str | None = None
    locator: dict[str, str] = Field(min_length=1)
    observed_value: JsonValue
    metric_id: str | None = None
    provenance: Provenance
    note: str | None = None

    @model_validator(mode="after")
    def _check_nature_and_origin(self) -> Evidence:
        if self.origin not in _EVIDENCE_ORIGINS:
            raise ValueError(
                f"Evidence origin {self.origin.value!r} is not allowed; an LLM, agent or reporter "
                "does not produce evidence"
            )
        if self.nature is EvidenceNature.EXPERIMENTAL and not self.experiment_id:
            raise ValueError("experimental evidence requires experiment_id")
        if self.provenance.run_id is None:
            raise ValueError("Evidence is an analysis object: provenance.run_id is required")
        return self


class EvidenceLink(ValueObject):
    """Relation between a claim and a piece of evidence; polarity lives here (ADR-014)."""

    evidence_id: str = Field(min_length=1)
    polarity: EvidencePolarity
