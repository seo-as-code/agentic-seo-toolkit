"""Source: the provider / system that supplies data (ADR-025, ADR-033).

Examples: ``gsc`` (Google Search Console), ``screaming_frog``, ``dataforseo``. A Source is
**not** a file or a response: acquired files are ``RawArtifact``s, acquisitions are
``Collection``s. ``Source.id`` is a stable slug aligned with the source catalogue (ADR-027).
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import Field, field_validator

from agentic_seo.models.base import EntityModel
from agentic_seo.models.enums import SourceType

_SLUG_RE = re.compile(r"^[a-z][a-z0-9_]*$")


class Source(EntityModel):
    name: str = Field(min_length=1)
    source_type: SourceType
    description: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("id")
    @classmethod
    def _check_slug(cls, value: str) -> str:
        if not _SLUG_RE.match(value):
            raise ValueError(f"Source.id must be a lowercase slug (catalogue id), got {value!r}")
        return value
