"""Collection: one concrete acquisition against a Source (ADR-025, ADR-033).

Minimal contract introduced to resolve C-1/C-2: identity, provider, capability and request.
Status, coverage, attempts, idempotency fields and import metadata (ADR-028,
`COLLECTOR_ARCHITECTURE.md` §4.4) are added in Phase 1B.1.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from agentic_seo.models.base import EntityModel, UtcDatetime


class Collection(EntityModel):
    project_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)  # provider (Source.id)
    capability_id: str = Field(min_length=1)  # e.g. "search.performance"
    requested_at: UtcDatetime
    request: dict[str, Any] = Field(default_factory=dict)  # canonical parameters, never secrets
    metadata: dict[str, Any] = Field(default_factory=dict)
