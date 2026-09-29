"""Run: one execution, the unit of reproducibility (spec §7.2, ADR-019)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from agentic_seo.models.base import EntityModel, UtcDatetime
from agentic_seo.models.metric import Period


class Run(EntityModel):
    """An analysis execution (ADR-025). Status transitions create new revisions.

    A Run does not acquire data: acquisitions are Collections, whose RawArtifacts live
    under ``collections/<collection_id>/raw/``. ``consumed_collection_ids`` is pending (OI-003, ADR-034).
    """

    project_id: str = Field(min_length=1)
    started_at: UtcDatetime
    finished_at: UtcDatetime | None = None
    period: Period
    comparison_period: Period | None = None
    config_snapshot_hash: str = Field(min_length=1)
    code_version: str = Field(min_length=1)
    tool_versions: dict[str, str] = Field(default_factory=dict)
    status: Literal["running", "completed", "failed"] = "running"

    @model_validator(mode="after")
    def _check_finish(self) -> Run:
        if self.status in ("completed", "failed") and self.finished_at is None:
            raise ValueError(f"finished_at is required when status is {self.status!r}")
        if self.finished_at is not None and self.finished_at < self.started_at:
            raise ValueError("finished_at must be >= started_at")
        return self
