"""Base classes for every model in the toolkit (spec §5, ADR-016).

- ``AgenticBaseModel``: shared config (``extra="forbid"``, ``frozen=True``) + ``schema_version``.
- ``ValueObject``: no identity; embedded inside other models or passed as a message.
- ``EntityModel``: has a stable ``id`` and a ``revision`` (spec §5.1, ADR-019).
"""

from __future__ import annotations

import hashlib
import re
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any, Self

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field

SCHEMA_VERSION = "0.1.0"

_LANGUAGE_RE = re.compile(r"^[a-z]{2}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_PINNED_REF_RE = re.compile(r"^(?P<id>[^@\s]+)@(?P<revision>[1-9][0-9]*)$")


def _to_utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


def _check_language(value: str) -> str:
    if not _LANGUAGE_RE.match(value):
        raise ValueError(f"language must be an ISO 639-1 code (two lowercase letters), got {value!r}")
    return value


def _check_sha256(value: str) -> str:
    if not _SHA256_RE.match(value):
        raise ValueError("expected a lowercase hex sha256 digest")
    return value


def _check_pinned_ref(value: str) -> str:
    if not _PINNED_REF_RE.match(value):
        raise ValueError(f"expected a pinned reference '<id>@<revision>', got {value!r}")
    return value


UtcDatetime = Annotated[AwareDatetime, AfterValidator(_to_utc)]
"""Timezone-aware datetime, normalised to UTC. Naive datetimes are rejected."""

LanguageCode = Annotated[str, AfterValidator(_check_language)]
Sha256 = Annotated[str, AfterValidator(_check_sha256)]
PinnedRef = Annotated[str, AfterValidator(_check_pinned_ref)]
"""Reference to one exact entity revision: ``"<id>@<revision>"`` (used only by AuditReport)."""

Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_id(prefix: str) -> str:
    """Stable identifier: ``<prefix>_<uuid4 hex>``."""
    return f"{prefix}_{uuid.uuid4().hex}"


def deterministic_id(prefix: str, *parts: str) -> str:
    """Deterministic identifier: ``<prefix>_<first 32 hex of sha256(parts)>`` (ADR-036, I-12).

    Parts are joined with an unambiguous separator (NUL), so ``("ab", "c")`` and ``("a", "bc")``
    never collide. Only declared inputs may be passed: no timestamps, random values or
    environment state.
    """
    digest = hashlib.sha256("\x00".join(parts).encode("utf-8")).hexdigest()
    return f"{prefix}_{digest[:32]}"


def pin(entity_id: str, revision: int) -> str:
    return f"{entity_id}@{revision}"


def split_pinned_ref(ref: str) -> tuple[str, int]:
    match = _PINNED_REF_RE.match(ref)
    if match is None:
        raise ValueError(f"invalid pinned reference {ref!r}")
    return match.group("id"), int(match.group("revision"))


def check_confidence_method(method: str, *, deterministic_allowed: bool) -> None:
    """Shared ``confidence_method`` rules (spec §6.1, ADR-013).

    ``method`` is a ``ConfidenceMethod`` value; compared as string to keep this module
    free of the enums import.
    """
    if method == "llm_self_reported":
        raise ValueError(
            "confidence_method 'llm_self_reported' is not valid for `confidence`; "
            "store it in metadata['llm_self_reported_confidence'] instead"
        )
    if method == "calibrated":
        raise ValueError("confidence_method 'calibrated' is not allowed in Phase 0 (no calibration exists)")
    if method == "deterministic" and not deterministic_allowed:
        raise ValueError("confidence_method 'deterministic' is only allowed on a Finding produced by a rule")


class AgenticBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = SCHEMA_VERSION


class ValueObject(AgenticBaseModel):
    """Value object: no identity of its own (spec §5)."""


class EntityModel(AgenticBaseModel):
    """Entity: persisted on its own and referenced by ``id`` (spec §5, §5.1)."""

    id: str = Field(min_length=1)
    revision: int = Field(default=1, ge=1)

    def new_revision(self, **changes: Any) -> Self:
        """Return the next revision of this entity with ``changes`` applied (re-validated)."""
        data = self.model_dump()
        data.update(changes)
        data["revision"] = self.revision + 1
        return type(self).model_validate(data)

    @property
    def ref(self) -> str:
        return pin(self.id, self.revision)
