"""SearchPerformance: one normalised search row, e.g. from GSC (spec §9.3, ADR-018)."""

from __future__ import annotations

from datetime import date as Date

from pydantic import AnyHttpUrl, Field, ValidationInfo, model_validator

from agentic_seo.models.base import EntityModel
from agentic_seo.models.metric import Period
from agentic_seo.models.provenance import Provenance

DEFAULT_CTR_TOLERANCE = 0.01
"""Absolute tolerance for ``ctr ≈ clicks / impressions`` (spec §33.4).

Override per validation with ``model_validate(data, context={"ctr_tolerance": x})``.
"""


class SearchPerformance(EntityModel):
    date: Date | None = None
    period: Period | None = None
    query: str | None = None
    page: AnyHttpUrl | None = None
    country: str | None = None  # free text: GSC uses ISO alpha-3 (spec §33.3)
    device: str | None = None
    search_type: str | None = None
    clicks: int = Field(ge=0)
    impressions: int = Field(ge=0)
    ctr: float = Field(ge=0.0, le=1.0)
    position: float = Field(ge=1.0)
    source_id: str = Field(min_length=1)  # provider (Source.id)
    raw_artifact_id: str = Field(min_length=1)  # the RawArtifact this row was normalized from
    provenance: Provenance

    @model_validator(mode="after")
    def _check_consistency(self, info: ValidationInfo) -> SearchPerformance:
        if self.provenance.run_id is not None:
            raise ValueError("SearchPerformance is acquisition data: provenance.run_id must be None")
        if self.date is None and self.period is None:
            raise ValueError("SearchPerformance requires date or period")
        if self.clicks > self.impressions:
            raise ValueError("clicks must be <= impressions")
        tolerance = DEFAULT_CTR_TOLERANCE
        if isinstance(info.context, dict) and "ctr_tolerance" in info.context:
            tolerance = float(info.context["ctr_tolerance"])
        expected = self.clicks / self.impressions if self.impressions else 0.0
        if abs(self.ctr - expected) > tolerance:
            raise ValueError(
                f"ctr {self.ctr} inconsistent with clicks/impressions {expected:.4f} (tolerance {tolerance})"
            )
        return self
