"""Experiment: a design to test a falsifiable hypothesis (spec §13.1, ADR-015).

Distinct from Run. Validators that need to resolve Runs or Evidence run in the
ReportAssembler (ADR-020). No experiment engine, assignment or statistics in Phase 0.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from agentic_seo.models.base import Confidence, EntityModel, UtcDatetime, ValueObject
from agentic_seo.models.enums import ConfidenceMethod, ExperimentDesign, ExperimentStatus


class ArmSpec(ValueObject):
    description: str = Field(min_length=1)
    unit_selector: str = Field(min_length=1)
    run_ids: list[str] = Field(default_factory=list)


class ExperimentResult(ValueObject):
    effect_size: float | None = None
    interval: tuple[float, float] | None = None
    p_value: float | None = Field(default=None, ge=0.0, le=1.0)
    method: str = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Confidence | None = None
    confidence_method: ConfidenceMethod | None = None

    @model_validator(mode="after")
    def _check(self) -> ExperimentResult:
        if self.confidence is not None and self.confidence_method is not ConfidenceMethod.STATISTICAL:
            raise ValueError("ExperimentResult.confidence is only allowed with confidence_method 'statistical'")
        if self.interval is not None and self.interval[0] > self.interval[1]:
            raise ValueError("interval lower bound must be <= upper bound")
        return self


class Experiment(EntityModel):
    project_id: str = Field(min_length=1)
    hypothesis: str = Field(min_length=1)
    diagnosis_id: str | None = None
    recommendation_id: str | None = None
    design: ExperimentDesign
    independent_variables: list[str] = Field(min_length=1)
    dependent_metrics: list[str] = Field(min_length=1)
    controlled_variables: list[str] = Field(default_factory=list)
    control: ArmSpec
    treatments: list[ArmSpec] = Field(min_length=1)
    unit_of_analysis: str = Field(min_length=1)
    evaluation_protocol: str = Field(min_length=1)
    minimum_detectable_effect: float | None = None
    threats_to_validity: list[str] = Field(default_factory=list)
    preregistered_at: UtcDatetime
    status: ExperimentStatus = ExperimentStatus.DESIGNED
    result: ExperimentResult | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self) -> Experiment:
        if self.result is not None and self.status not in (ExperimentStatus.COMPLETED, ExperimentStatus.INCONCLUSIVE):
            raise ValueError("result is only allowed when status is 'completed' or 'inconclusive'")
        return self
