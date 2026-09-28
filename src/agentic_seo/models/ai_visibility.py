"""AIVisibilityObservation: one answer-engine response for one prompt repetition (spec §9.6).

Aligned with the GEO Gauntlet protocol of ``geo-visibility-toolkit`` at model level only.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import AnyHttpUrl, Field, model_validator

from agentic_seo.models.base import EntityModel, LanguageCode, UtcDatetime, ValueObject


class EntityMention(ValueObject):
    entity_id: str = Field(min_length=1)
    position: int = Field(ge=1)
    context: str | None = None


class Citation(ValueObject):
    url: AnyHttpUrl
    domain: str = Field(min_length=1)
    position: int = Field(ge=1)
    entity_id: str | None = None


class AIVisibilityObservation(EntityModel):
    query: str = Field(min_length=1)
    prompt_id: str | None = None
    prompt_text: str | None = None
    prompt_version: str | None = None
    engine: str = Field(min_length=1)
    engine_version: str | None = None
    model: str | None = None
    country: str | None = None
    language: LanguageCode | None = None
    observed_at: UtcDatetime
    repetition_index: int = Field(ge=1)
    repetitions_total: int = Field(ge=1)
    response_text: str | None = None
    response_ref: str | None = None
    entities_mentioned: list[EntityMention] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)  # entity_ids explicitly recommended
    sentiment: str | None = None
    sentiment_basis: str | None = None
    visibility: Literal["mentioned", "cited", "recommended", "absent"]
    source_id: str = Field(min_length=1)  # provider (Source.id)
    raw_artifact_id: str = Field(min_length=1)  # the RawArtifact (response, run log) it comes from
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self) -> AIVisibilityObservation:
        if self.repetition_index > self.repetitions_total:
            raise ValueError("repetition_index must be <= repetitions_total")
        if self.sentiment is not None and not self.sentiment_basis:
            raise ValueError("sentiment requires sentiment_basis")
        return self
