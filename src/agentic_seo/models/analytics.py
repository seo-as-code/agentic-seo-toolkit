"""AnalyticsData: generic aggregated analytics row, e.g. GA4 (spec §9.4, ADR-018).

Aggregates only. Never store user or client identifiers (docs/DATA_GOVERNANCE.md).
"""

from __future__ import annotations

from pydantic import Field, model_validator

from agentic_seo.models.base import EntityModel
from agentic_seo.models.metric import Period
from agentic_seo.models.provenance import Provenance


class AnalyticsData(EntityModel):
    period: Period
    dimensions: dict[str, str] = Field(default_factory=dict)
    metrics: dict[str, float] = Field(min_length=1)
    property_id: str | None = None
    source_id: str = Field(min_length=1)  # provider (Source.id)
    raw_artifact_id: str = Field(min_length=1)  # the RawArtifact this row was normalized from
    provenance: Provenance

    @model_validator(mode="after")
    def _check_acquisition(self) -> AnalyticsData:
        if self.provenance.run_id is not None:
            raise ValueError("AnalyticsData is acquisition data: provenance.run_id must be None")
        return self
