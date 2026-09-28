"""Entity: general entity model for entity engineering (spec §9.5, ADR-008).

Independent from ``ai-search-diagnostic-lab``'s research ``Entity``; a future adapter maps them.
"""

from __future__ import annotations

from typing import Any

from pydantic import AnyHttpUrl, Field

from agentic_seo.models.base import EntityModel, ValueObject
from agentic_seo.models.provenance import Provenance


class EntityRelationship(ValueObject):
    type: str = Field(min_length=1)
    target_entity_id: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)


class Entity(EntityModel):
    name: str = Field(min_length=1)
    type: str = Field(min_length=1)
    aliases: list[str] = Field(default_factory=list)
    urls: list[AnyHttpUrl] = Field(default_factory=list)
    identifiers: dict[str, str] = Field(default_factory=dict)
    attributes: dict[str, Any] = Field(default_factory=dict)
    relationships: list[EntityRelationship] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)  # providers (Source.id)
    provenance: Provenance
