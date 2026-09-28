"""WorkflowState: framework-independent, JSON-serialisable workflow state (spec §14).

Mutable (state model), persisted as ``runs/<run_id>/state.json``.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import ConfigDict, Field

from agentic_seo.models.base import AgenticBaseModel, UtcDatetime, ValueObject


class StepRecord(ValueObject):
    step_name: str = Field(min_length=1)
    status: Literal["pending", "running", "completed", "failed", "skipped"]
    started_at: UtcDatetime | None = None
    finished_at: UtcDatetime | None = None


class PendingAction(ValueObject):
    tool_name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)
    reason: str = Field(min_length=1)


class ErrorRecord(ValueObject):
    step: str = Field(min_length=1)
    message: str = Field(min_length=1)
    recoverable: bool


class WorkflowState(AgenticBaseModel):
    model_config = ConfigDict(extra="forbid", frozen=False, validate_assignment=True)

    run_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    available_collection_ids: list[str] = Field(default_factory=list)
    completed_steps: list[StepRecord] = Field(default_factory=list)
    finding_ids: list[str] = Field(default_factory=list)
    diagnosis_ids: list[str] = Field(default_factory=list)
    recommendation_ids: list[str] = Field(default_factory=list)
    pending_actions: list[PendingAction] = Field(default_factory=list)
    errors: list[ErrorRecord] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
