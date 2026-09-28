"""AuditReport: a manifest of pinned references, not a container (spec §15, ADR-012/019/021).

Every reference is ``"<id>@<revision>"``. Resolution and referential integrity live in
``agentic_seo.reports.assembler``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from agentic_seo.models.base import EntityModel, LanguageCode, PinnedRef, Sha256, UtcDatetime
from agentic_seo.models.provenance import Provenance


class AuditReport(EntityModel):
    project_id: PinnedRef
    run_ids: list[PinnedRef] = Field(min_length=1)
    source_ids: list[PinnedRef] = Field(default_factory=list)  # providers (Source)
    collection_ids: list[PinnedRef] = Field(default_factory=list)  # acquisitions
    raw_artifact_ids: list[PinnedRef] = Field(default_factory=list)  # physical artifacts
    evidence_ids: list[PinnedRef] = Field(default_factory=list)
    finding_ids: list[PinnedRef] = Field(default_factory=list)
    diagnosis_ids: list[PinnedRef] = Field(default_factory=list)
    recommendation_ids: list[PinnedRef] = Field(default_factory=list)
    metric_ids: list[PinnedRef] = Field(default_factory=list)
    experiment_ids: list[PinnedRef] = Field(default_factory=list)
    limitations: list[str] = Field(min_length=1)
    audience: Literal["technical", "executive"]
    language: LanguageCode
    provenance: Provenance
    content_hash: Sha256
    generated_at: UtcDatetime
