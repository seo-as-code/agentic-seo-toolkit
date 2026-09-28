"""Recommendation: an implementable ticket derived from diagnoses (spec §12, ADR-011).

``confidence`` measures whether the intervention addresses the diagnosis, not the
probability of achieving the expected impact (spec §6.1). Status changes are new
revisions (ADR-019).
"""

from __future__ import annotations

from typing import Any

from pydantic import AnyHttpUrl, Field, model_validator

from agentic_seo.models.base import Confidence, EntityModel, UtcDatetime, ValueObject, check_confidence_method
from agentic_seo.models.enums import ConfidenceMethod, Effort, ExperimentDesign, Priority, RecommendationStatus


class ValidationPlan(ValueObject):
    metric: str = Field(min_length=1)
    baseline: float | None = None
    target: float
    measure_after_days: int = Field(gt=0)
    design: ExperimentDesign
    experiment_id: str | None = None


class Outcome(ValueObject):
    observed_value: float
    measured_at: UtcDatetime
    run_id: str = Field(min_length=1)
    experiment_id: str | None = None


class Recommendation(EntityModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    rationale: str = Field(min_length=1)
    supporting_diagnosis_ids: list[str] = Field(min_length=1)
    affected_area: str = Field(min_length=1)
    affected_urls: list[AnyHttpUrl] = Field(default_factory=list)
    priority: Priority
    expected_impact: str = Field(min_length=1)
    target_metric: str | None = None
    implementation_difficulty: Effort
    owner_team: str = Field(min_length=1)
    acceptance_criteria: list[str] = Field(min_length=1)
    validation: ValidationPlan
    status: RecommendationStatus = RecommendationStatus.PROPOSED
    outcome: Outcome | None = None
    confidence: Confidence
    confidence_method: ConfidenceMethod
    confidence_basis: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self) -> Recommendation:
        check_confidence_method(self.confidence_method.value, deterministic_allowed=False)
        return self
