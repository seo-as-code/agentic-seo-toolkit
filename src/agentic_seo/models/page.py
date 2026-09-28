"""Page: snapshot of an analysed URL at a point in time (spec §9.2). No crawler in Phase 0."""

from __future__ import annotations

from pydantic import AnyHttpUrl, Field

from agentic_seo.models.base import EntityModel, LanguageCode, UtcDatetime


class Page(EntityModel):
    url: AnyHttpUrl
    observed_at: UtcDatetime
    source_id: str = Field(min_length=1)  # provider (Source.id)
    raw_artifact_id: str = Field(min_length=1)  # the RawArtifact this snapshot comes from
    canonical: AnyHttpUrl | None = None
    status_code: int | None = Field(default=None, ge=100, le=599)
    title: str | None = None
    meta_description: str | None = None
    headings: dict[str, list[str]] = Field(default_factory=dict)
    content_hash: str | None = None
    word_count: int | None = Field(default=None, ge=0)
    language: LanguageCode | None = None
    hreflang: dict[str, AnyHttpUrl] = Field(default_factory=dict)
    indexable: bool | None = None
    indexability_reason: str | None = None
    internal_links_out: int | None = Field(default=None, ge=0)
    internal_links_in: int | None = Field(default=None, ge=0)
    structured_data_types: list[str] = Field(default_factory=list)
    performance_metric_ids: list[str] = Field(default_factory=list)
    entity_ids: list[str] = Field(default_factory=list)
