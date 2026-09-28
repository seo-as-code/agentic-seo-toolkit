"""ToolSpec / ToolResult: contract messages for future agents (spec §13). Model only."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, model_validator

from agentic_seo.models.base import UtcDatetime, ValueObject


class ToolSpec(ValueObject):
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str = Field(min_length=1)
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    side_effects: bool


class ToolResult(ValueObject):
    tool_name: str = Field(min_length=1)
    tool_version: str = Field(min_length=1)
    call_id: str = Field(min_length=1)
    status: Literal["success", "error"]
    output_ref: str | None = None
    error: str | None = None
    started_at: UtcDatetime
    finished_at: UtcDatetime

    @model_validator(mode="after")
    def _check(self) -> ToolResult:
        if self.finished_at < self.started_at:
            raise ValueError("finished_at must be >= started_at")
        if self.status == "error" and not self.error:
            raise ValueError("error message is required when status is 'error'")
        return self
