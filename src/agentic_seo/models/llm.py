"""LLMCall: trace record of one LLM invocation (spec §13). Model only; no SDK in Phase 0."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from agentic_seo.models.base import EntityModel, UtcDatetime


class LLMCall(EntityModel):
    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    model_version: str | None = None
    prompt_id: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    prompt_hash: str = Field(min_length=1)
    parameters: dict[str, Any] = Field(default_factory=dict)
    input_ref: str = Field(min_length=1)
    output_ref: str | None = None
    tokens_in: int | None = Field(default=None, ge=0)
    tokens_out: int | None = Field(default=None, ge=0)
    cost: float | None = Field(default=None, ge=0.0)
    started_at: UtcDatetime
    latency_ms: int | None = Field(default=None, ge=0)
    run_id: str = Field(min_length=1)
