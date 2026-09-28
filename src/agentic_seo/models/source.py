"""Source: a data source instance collected within a run (spec §7.3)."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from agentic_seo.models.base import EntityModel, Sha256, UtcDatetime
from agentic_seo.models.enums import SourceType
from agentic_seo.models.provenance import Provenance


class Source(EntityModel):
    type: SourceType
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    collected_at: UtcDatetime
    run_id: str = Field(min_length=1)
    raw_location: str = Field(min_length=1)
    raw_hash: Sha256
    metadata: dict[str, Any] = Field(default_factory=dict)
    provenance: Provenance
