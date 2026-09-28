"""Project / Site (spec §7.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from agentic_seo.models.base import EntityModel, LanguageCode


class Project(EntityModel):
    name: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    countries: list[str] = Field(default_factory=list)
    languages: list[LanguageCode] = Field(default_factory=list)
    sector: str | None = None
    confidentiality: Literal["public", "client_confidential", "anonymized"] = "client_confidential"
    metadata: dict[str, Any] = Field(default_factory=dict)
