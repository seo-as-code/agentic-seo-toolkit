"""RawArtifact: the physical file / response acquired by a Collection (ADR-025, ADR-033).

Stored under ``collections/<collection_id>/raw/``. Immutable. Belongs to exactly one
Collection and never to a Run.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from agentic_seo.models.base import EntityModel, Sha256, UtcDatetime
from agentic_seo.models.provenance import Provenance


class RawArtifact(EntityModel):
    collection_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)  # provider (Source.id), same as its Collection's
    raw_location: str = Field(min_length=1)  # absolute file URI
    raw_hash: Sha256
    acquired_at: UtcDatetime
    content_type: str | None = None
    original_name: str | None = None
    size_bytes: int = Field(ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)
    provenance: Provenance

    @model_validator(mode="after")
    def _check_acquisition_provenance(self) -> RawArtifact:
        if self.provenance.run_id is not None:
            raise ValueError("RawArtifact provenance must not carry a run_id: raw belongs to a Collection")
        if self.collection_id not in self.provenance.collection_ids:
            raise ValueError("RawArtifact provenance must include its collection_id")
        return self
