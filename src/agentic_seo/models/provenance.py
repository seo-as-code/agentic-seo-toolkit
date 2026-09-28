"""Provenance and lineage (spec §8, ADR-005, ADR-014, ADR-018)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from pydantic import Field, JsonValue, model_validator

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
    source_ids: list[str] = Field(default_factory=list)
    run_id: str = Field(min_length=1)
    steps: list[TransformationStep] = Field(default_factory=list)


def compose_provenance(inputs: Iterable[Provenance], step: TransformationStep) -> Provenance:
    """Union of the inputs' provenance + this layer's step (ADR-018).

    All inputs must share the same ``run_id``. ``source_ids`` are unioned and ``steps``
    are de-duplicated by ``step_id``, preserving first-seen order.
    """
    inputs = list(inputs)
    if not inputs:
        raise ValueError("compose_provenance requires at least one input provenance")
    run_ids = {p.run_id for p in inputs}
    if len(run_ids) != 1:
        raise ValueError(f"cannot compose provenance across runs: {sorted(run_ids)}")

    source_ids: list[str] = []
    steps: list[TransformationStep] = []
    seen_steps: set[str] = set()
    for prov in inputs:
        for source_id in prov.source_ids:
            if source_id not in source_ids:
                source_ids.append(source_id)
        for existing in prov.steps:
            if existing.step_id not in seen_steps:
                seen_steps.add(existing.step_id)
                steps.append(existing)
    if step.step_id in seen_steps:
        raise ValueError(f"step {step.step_id!r} already present in input provenance")
    steps.append(step)
    return Provenance(source_ids=source_ids, run_id=run_ids.pop(), steps=steps)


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
    source_id: str = Field(min_length=1)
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
        return self


class EvidenceLink(ValueObject):
    """Relation between a claim and a piece of evidence; polarity lives here (ADR-014)."""

    evidence_id: str = Field(min_length=1)
    polarity: EvidencePolarity
