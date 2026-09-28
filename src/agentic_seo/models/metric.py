"""Metric and Period (spec §9.1). Metric is an entity with provenance (ADR-018)."""

from __future__ import annotations

from datetime import date

from pydantic import Field, model_validator

from agentic_seo.models.base import EntityModel, ValueObject
from agentic_seo.models.provenance import Provenance


class Period(ValueObject):
    start: date
    end: date

    @model_validator(mode="after")
    def _check_order(self) -> Period:
        if self.start > self.end:
            raise ValueError("Period.start must be <= Period.end")
        return self


class Metric(EntityModel):
    name: str = Field(min_length=1)
    value: float
    unit: str = Field(min_length=1)
    period: Period
    comparison_value: float | None = None
    delta_abs: float | None = None
    delta_pct: float | None = None
    dimensions: dict[str, str] = Field(default_factory=dict)
    source_id: str = Field(min_length=1)  # provider (Source.id); raw artifacts via provenance
    provenance: Provenance

    @model_validator(mode="after")
    def _check_analysis(self) -> Metric:
        if self.provenance.run_id is None:
            raise ValueError("Metric is an analysis object: provenance.run_id is required")
        return self
