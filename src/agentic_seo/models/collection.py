"""Collection: one concrete acquisition against a Source (ADR-025, ADR-028, ADR-033, ADR-034).

A Collection is the **anchor** of acquisition provenance: it has no ``provenance`` of its own
(``COLLECTOR_ARCHITECTURE.md`` §5.1). Its RawArtifacts point to it through
``RawArtifact.collection_id`` (authoritative link); ``raw_artifact_ids`` is a derived listing.

Lifecycle (every change is a new revision, never an overwrite)::

    requested ──► acquiring ──► complete | partial | failed
        └────────► not_attempted

Retries are ``attempts`` inside the same Collection; they never create a new Collection.
Cross-revision rules (legal transitions, immutable fields, append-only lists) live in
``check_collection_revision``; the storage applies them on every ``put``.

``mode`` (ADR-040) is mandatory, immutable and part of ``request_fingerprint``. ``import_metadata``
(ADR-038 A1) exists if and only if ``mode`` is ``import_export`` and is immutable too. The model
checks only the envelope's structure: conformity with the source's import catalog is decided by
the normalization (ADR-039), and that ``mode`` is admitted by the capability is checked by whoever
creates the Collection (it needs the catalog).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Self

from pydantic import Field, JsonValue, model_validator

from agentic_seo.models.base import EntityModel, Sha256, UtcDatetime, ValueObject, utc_now
from agentic_seo.models.enums import (
    AcquisitionOutcome,
    CollectionMode,
    CollectionStatus,
    ImportEntryBasis,
    ImportEntryState,
    SkipReason,
)

TERMINAL_STATUSES = frozenset(
    {
        CollectionStatus.COMPLETE,
        CollectionStatus.PARTIAL,
        CollectionStatus.FAILED,
        CollectionStatus.NOT_ATTEMPTED,
    }
)
"""Final states: a Collection in one of them accepts no further revision."""

SUCCESS_OUTCOMES = frozenset({AcquisitionOutcome.OK, AcquisitionOutcome.OK_EMPTY})

ALLOWED_TRANSITIONS: dict[CollectionStatus, frozenset[CollectionStatus]] = {
    CollectionStatus.REQUESTED: frozenset({CollectionStatus.ACQUIRING, CollectionStatus.NOT_ATTEMPTED}),
    CollectionStatus.ACQUIRING: frozenset(
        {
            CollectionStatus.ACQUIRING,  # a new attempt or new raw artifacts while acquiring
            CollectionStatus.COMPLETE,
            CollectionStatus.PARTIAL,
            CollectionStatus.FAILED,
        }
    ),
    CollectionStatus.COMPLETE: frozenset(),
    CollectionStatus.PARTIAL: frozenset(),
    CollectionStatus.FAILED: frozenset(),
    CollectionStatus.NOT_ATTEMPTED: frozenset(),
}

IMMUTABLE_FIELDS = (
    "project_id",
    "source_id",
    "capability_id",
    "mode",
    "requested_at",
    "request",
    "request_fingerprint",
    "import_metadata",
)
"""Identity of the acquisition: fixed at revision 1 (ADR-034, ADR-040)."""


def compute_request_fingerprint(
    source_id: str, capability_id: str, mode: CollectionMode, request: dict[str, JsonValue]
) -> str:
    """sha256 of the canonical JSON of ``source_id + capability_id + mode + request`` (ADR-034, ADR-040).

    Excludes timestamps, the project (fingerprints are compared inside one project's store),
    ``import_metadata`` and anything not in ``request``. Canonical form: sorted keys, no
    whitespace, UTF-8.
    """
    canonical = json.dumps(
        {"source_id": source_id, "capability_id": capability_id, "mode": mode.value, "request": request},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _fingerprint_from_data(data: dict[str, Any]) -> str:
    if not all(name in data for name in ("source_id", "capability_id", "mode", "request")):
        return ""  # an identity field already failed validation; that error is the one reported
    return compute_request_fingerprint(data["source_id"], data["capability_id"], data["mode"], data["request"])


class ImportCatalogRef(ValueObject):
    """The source's import catalog the envelope was filled against: id + version (ADR-038 A1)."""

    catalog_id: str = Field(min_length=1)
    version: str = Field(min_length=1)


class ImportEvidence(ValueObject):
    """What makes an entry ``artifact_verified``: a RawArtifact of the same Collection + method.

    The model checks the shape only; that the artifact belongs to the Collection needs the store.
    """

    raw_artifact_id: str = Field(min_length=1)
    method: str = Field(min_length=1)


class ImportMetadataEntry(ValueObject):
    """One entry of the import context: exactly one of ``known`` | ``unknown`` | ``not_applicable``.

    ``value`` and ``basis`` exist if and only if ``known`` (``None`` counts as no value);
    ``artifact_verified`` requires ``evidence``; ``not_applicable`` requires ``justification``.
    """

    state: ImportEntryState
    value: JsonValue = None
    basis: ImportEntryBasis | None = None
    evidence: ImportEvidence | None = None
    justification: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _check_state(self) -> Self:
        known = self.state is ImportEntryState.KNOWN
        if known != (self.value is not None):
            raise ValueError("an import entry has a value if and only if it is known")
        if known != (self.basis is not None):
            raise ValueError("an import entry has a basis if and only if it is known")
        if (self.basis is ImportEntryBasis.ARTIFACT_VERIFIED) != (self.evidence is not None):
            raise ValueError("an import entry has evidence if and only if its basis is artifact_verified")
        if (self.state is ImportEntryState.NOT_APPLICABLE) != (self.justification is not None):
            raise ValueError("an import entry has a justification if and only if it is not_applicable")
        return self


class ImportMetadataGroup(ValueObject):
    """A group of entries (e.g. ``extraction_config``); its sub-entries have the same states."""

    entries: dict[str, ImportMetadataEntry] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_keys(self) -> Self:
        if any(not key for key in self.entries):
            raise ValueError("import entry names must be non-empty")
        return self


class ImportMetadataEnvelope(ValueObject):
    """Generic import context of an ``import_export`` Collection (ADR-038 A1, SPEC-PIPE-001 C4).

    Holds only what the RAW does not contain; nothing derivable is declared. At this generic
    level no content entry is mandatory: the source's import catalog decides that, and the
    normalization checks it (a non-conforming context is ``rejected``, ADR-039).
    """

    catalog: ImportCatalogRef
    declared_by: str | None = Field(default=None, min_length=1)  # alias or role, never personal data
    notes: str | None = None  # informative only
    entries: dict[str, ImportMetadataEntry | ImportMetadataGroup] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_envelope(self) -> Self:
        if any(not key for key in self.entries):
            raise ValueError("import entry names must be non-empty")
        leaves: list[ImportMetadataEntry] = []
        for item in self.entries.values():
            leaves.extend(item.entries.values() if isinstance(item, ImportMetadataGroup) else [item])
        if self.declared_by is None and any(e.basis is ImportEntryBasis.DECLARED for e in leaves):
            raise ValueError("declared_by is required when an entry has basis 'declared'")
        return self


class CollectionAttempt(ValueObject):
    """One try at performing the acquisition (ADR-028). Retries append attempts."""

    attempt: int = Field(ge=1)
    at: UtcDatetime
    outcome: AcquisitionOutcome
    message: str | None = None  # never secrets


class FailedUnit(ValueObject):
    """A unit (URL, page, task…) whose acquisition failed at transport level (ADR-035)."""

    unit: str = Field(min_length=1)
    outcome: AcquisitionOutcome
    message: str | None = None  # never secrets

    @model_validator(mode="after")
    def _check_failure(self) -> Self:
        if self.outcome in SUCCESS_OUTCOMES:
            raise ValueError(f"a failed unit cannot have a successful outcome ({self.outcome.value!r})")
        return self


class SkippedUnit(ValueObject):
    """A unit deliberately not requested because of a policy (ADR-035). Not a failure."""

    unit: str = Field(min_length=1)
    reason: SkipReason


class CoverageReport(ValueObject):
    """What an acquisition obtained, failed and skipped (ADR-028 §6.2, ADR-035).

    Generic acquisition infrastructure: ``unit`` is whatever the capability counts (a URL, a
    page of results, a task). ``expected_units`` is ``None`` when unknown in advance (a crawl).
    """

    expected_units: int | None = Field(default=None, ge=0)
    obtained_units: int = Field(default=0, ge=0)
    failed_units: list[FailedUnit] = Field(default_factory=list)
    skipped_units: list[SkippedUnit] = Field(default_factory=list)
    truncated: bool = False
    truncation_reason: str | None = None
    known_gaps: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_truncation(self) -> Self:
        if self.truncated and not self.truncation_reason:
            raise ValueError("truncation_reason is required when truncated is true")
        if self.truncation_reason and not self.truncated:
            raise ValueError("truncation_reason is only allowed when truncated is true")
        return self


class Collection(EntityModel):
    project_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)  # provider (Source.id)
    capability_id: str = Field(min_length=1)  # e.g. "crawl.page_inventory"
    mode: CollectionMode  # mandatory, immutable, part of the fingerprint (ADR-040)
    requested_at: UtcDatetime
    request: dict[str, JsonValue] = Field(default_factory=dict)  # canonical parameters, never secrets
    request_fingerprint: Sha256 = Field(default_factory=_fingerprint_from_data)
    import_metadata: ImportMetadataEnvelope | None = None  # if and only if mode is import_export
    status: CollectionStatus = CollectionStatus.REQUESTED
    started_at: UtcDatetime | None = None
    finished_at: UtcDatetime | None = None
    attempts: list[CollectionAttempt] = Field(default_factory=list)
    # derived listing of this acquisition's raws; the authoritative link is RawArtifact.collection_id
    raw_artifact_ids: list[str] = Field(default_factory=list)
    coverage: CoverageReport | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_local_consistency(self) -> Self:
        expected = compute_request_fingerprint(self.source_id, self.capability_id, self.mode, self.request)
        if self.request_fingerprint != expected:
            raise ValueError("request_fingerprint does not match source_id + capability_id + mode + request")
        if (self.mode is CollectionMode.IMPORT_EXPORT) != (self.import_metadata is not None):
            raise ValueError("import_metadata is required if and only if mode is 'import_export'")
        if [a.attempt for a in self.attempts] != list(range(1, len(self.attempts) + 1)):
            raise ValueError("attempts must be numbered 1..n in order")
        if len(set(self.raw_artifact_ids)) != len(self.raw_artifact_ids):
            raise ValueError("raw_artifact_ids must be unique")
        if self.started_at is not None and self.started_at < self.requested_at:
            raise ValueError("started_at must be >= requested_at")
        if self.finished_at is not None and self.finished_at < (self.started_at or self.requested_at):
            raise ValueError("finished_at must be >= started_at (or requested_at)")

        status = self.status
        if status is CollectionStatus.REQUESTED:
            if self.started_at or self.finished_at or self.attempts or self.raw_artifact_ids or self.coverage:
                raise ValueError("a requested collection has no start, finish, attempts, raw artifacts or coverage")
        elif status is CollectionStatus.NOT_ATTEMPTED:
            if self.started_at or self.attempts or self.raw_artifact_ids or self.coverage:
                raise ValueError("a not_attempted collection has no start, attempts, raw artifacts or coverage")
            if self.finished_at is None:
                raise ValueError("finished_at is required when status is 'not_attempted'")
        elif status is CollectionStatus.ACQUIRING:
            if self.started_at is None:
                raise ValueError("started_at is required when status is 'acquiring'")
            if self.finished_at is not None:
                raise ValueError("an acquiring collection has no finished_at")
        else:  # complete, partial, failed
            if self.started_at is None or self.finished_at is None:
                raise ValueError(f"started_at and finished_at are required when status is {status.value!r}")
            if not self.attempts:
                raise ValueError(f"a {status.value!r} collection records at least one attempt")
            last = self.attempts[-1].outcome
            if status is CollectionStatus.COMPLETE and last not in SUCCESS_OUTCOMES:
                raise ValueError(f"a complete collection must end with a successful attempt, got {last.value!r}")
            if status is CollectionStatus.FAILED and last in SUCCESS_OUTCOMES:
                raise ValueError(f"a failed collection cannot end with a successful attempt ({last.value!r})")
            if (
                status is CollectionStatus.COMPLETE
                and self.coverage is not None
                and (self.coverage.truncated or self.coverage.failed_units)
            ):
                raise ValueError("a complete collection cannot be truncated or have failed units; use 'partial'")
        return self

    # -- lifecycle helpers: each returns the next revision (pure; the caller persists it) --

    def start(self, at: UtcDatetime | None = None) -> Self:
        return self._advance(status=CollectionStatus.ACQUIRING, started_at=at or utc_now())

    def record_attempt(
        self, outcome: AcquisitionOutcome, *, message: str | None = None, at: UtcDatetime | None = None
    ) -> Self:
        number = len(self.attempts) + 1
        attempt = CollectionAttempt(attempt=number, at=at or utc_now(), outcome=outcome, message=message)
        return self._advance(attempts=[*self.attempts, attempt])

    def add_raw_artifacts(self, raw_artifact_ids: list[str]) -> Self:
        return self._advance(raw_artifact_ids=[*self.raw_artifact_ids, *raw_artifact_ids])

    def set_coverage(self, coverage: CoverageReport) -> Self:
        return self._advance(coverage=coverage)

    def finish(self, status: CollectionStatus, at: UtcDatetime | None = None) -> Self:
        if status not in TERMINAL_STATUSES:
            raise ValueError(f"finish() requires a terminal status, got {status.value!r}")
        return self._advance(status=status, finished_at=at or utc_now())

    def _advance(self, **changes: Any) -> Self:
        nxt = self.new_revision(**changes)
        check_collection_revision(self, nxt)
        return nxt


def check_collection_revision(previous: Collection, current: Collection) -> None:
    """Rules between two consecutive revisions of one Collection (append-only, ADR-034).

    - same ``id``; ``current.revision == previous.revision + 1``;
    - legal status transition (``ALLOWED_TRANSITIONS``; terminal states are final);
    - acquisition identity (``IMMUTABLE_FIELDS``) unchanged;
    - ``started_at`` unchanged once set;
    - ``attempts`` and ``raw_artifact_ids`` only grow (the previous list is a prefix).
    """
    if current.id != previous.id:
        raise ValueError(f"collection id changed: {previous.id} -> {current.id}")
    if current.revision != previous.revision + 1:
        raise ValueError(f"collection {current.id}: revision {current.revision} does not follow {previous.revision}")
    if current.status not in ALLOWED_TRANSITIONS[previous.status]:
        raise ValueError(
            f"collection {current.id}: illegal transition {previous.status.value!r} -> {current.status.value!r}"
        )
    for name in IMMUTABLE_FIELDS:
        if getattr(current, name) != getattr(previous, name):
            raise ValueError(f"collection {current.id}: {name} is immutable")
    if previous.started_at is not None and current.started_at != previous.started_at:
        raise ValueError(f"collection {current.id}: started_at is immutable once set")
    if current.attempts[: len(previous.attempts)] != previous.attempts:
        raise ValueError(f"collection {current.id}: attempts are append-only")
    if current.raw_artifact_ids[: len(previous.raw_artifact_ids)] != previous.raw_artifact_ids:
        raise ValueError(f"collection {current.id}: raw_artifact_ids are append-only")
