"""Generic acquisition lifecycle (ADR-035, K-1).

``AcquisitionRunner`` owns the lifecycle of a ``Collection`` so that collectors do not:

    requested ──(runner)──► acquiring ──(task.acquire)──► raws stored while acquiring
              ──(runner)──► attempt + coverage + raw listing ──► complete | partial | failed

A collector only implements ``AcquisitionTask.acquire``: it writes raw bytes through the
``RawSink`` and returns an ``AcquisitionReport`` (outcome + coverage). The runner derives the
terminal status with ``terminal_status`` and persists every step as a new revision.

Minimal contract for 1B.2; 1B.4 generalises it for every collector without breaking it.
One attempt per run: retry policies, backoff and scheduling are out of scope. If the task
raises an unexpected exception, the collection is left ``acquiring`` (visibly unfinished) and
the exception propagates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol, TypeVar

from agentic_seo.models import Collection, CoverageReport, EntityModel, Project, RawArtifact
from agentic_seo.models.collection import SUCCESS_OUTCOMES
from agentic_seo.models.enums import AcquisitionOutcome, CollectionStatus

E = TypeVar("E", bound=EntityModel)


class RawStore(Protocol):
    """What the runner needs from storage (``FilesystemRepository`` conforms)."""

    project_id: str

    def put(self, obj: EntityModel) -> str: ...

    def get(self, model: type[E], id: str, revision: int | None = None) -> E: ...

    def revisions(self, model: type[EntityModel], id: str) -> int: ...

    def ingest_bytes(
        self,
        content: bytes,
        *,
        collection: Collection,
        original_name: str | None = None,
        suffix: str | None = None,
        content_type: str | None = None,
        acquired_at: datetime | None = None,
        metadata: dict[str, Any] | None = None,
        producer_id: str = ...,
        producer_version: str = ...,
    ) -> RawArtifact: ...


@dataclass
class RawSink:
    """Stores raw bytes as RawArtifacts of the collection being acquired, in order."""

    store: RawStore
    collection: Collection
    producer_id: str
    producer_version: str
    artifacts: list[RawArtifact] = field(default_factory=list)

    def write(
        self,
        content: bytes,
        *,
        content_type: str | None,
        suffix: str | None,
        acquired_at: datetime,
        metadata: dict[str, Any],
    ) -> RawArtifact:
        artifact = self.store.ingest_bytes(
            content,
            collection=self.collection,
            suffix=suffix,
            content_type=content_type,
            acquired_at=acquired_at,
            metadata=metadata,
            producer_id=self.producer_id,
            producer_version=self.producer_version,
        )
        self.store.put(artifact)
        self.artifacts.append(artifact)
        return artifact


@dataclass(frozen=True)
class AcquisitionReport:
    """What a task returns: the attempt's outcome and the coverage of what it did."""

    outcome: AcquisitionOutcome
    coverage: CoverageReport
    message: str | None = None


class AcquisitionTask(Protocol):
    def acquire(self, project: Project, collection: Collection, sink: RawSink) -> AcquisitionReport: ...


def terminal_status(report: AcquisitionReport) -> CollectionStatus:
    """``complete``: success, nothing truncated or failed. ``partial``: success with gaps, or a
    failure after obtaining something. ``failed``: failure with nothing obtained."""
    coverage = report.coverage
    if report.outcome in SUCCESS_OUTCOMES:
        if coverage.truncated or coverage.failed_units:
            return CollectionStatus.PARTIAL
        return CollectionStatus.COMPLETE
    return CollectionStatus.PARTIAL if coverage.obtained_units > 0 else CollectionStatus.FAILED


class AcquisitionRunner:
    def __init__(self, store: RawStore, *, producer_id: str, producer_version: str) -> None:
        self.store = store
        self.producer_id = producer_id
        self.producer_version = producer_version

    def run(
        self,
        project: Project,
        collection: Collection,
        task: AcquisitionTask,
        *,
        clock_now: datetime,
        finished_at: datetime | None = None,
    ) -> tuple[Collection, list[RawArtifact]]:
        """Run ``task`` for a ``requested`` collection; returns its final revision and raws.

        ``clock_now`` is the start time; ``finished_at`` defaults to the last raw's time or the start.
        """
        if collection.project_id != project.id:
            raise ValueError(f"collection {collection.id} belongs to project {collection.project_id}")
        if collection.status is not CollectionStatus.REQUESTED:
            raise ValueError(f"collection {collection.id} is {collection.status.value!r}, expected 'requested'")
        if self.store.revisions(Collection, collection.id) == 0:
            self.store.put(collection)
        current = collection.start(at=clock_now)
        self.store.put(current)

        sink = RawSink(self.store, current, self.producer_id, self.producer_version)
        report = task.acquire(project, current, sink)

        end = finished_at or max([clock_now, *(a.acquired_at for a in sink.artifacts)])
        current = current.record_attempt(report.outcome, message=report.message, at=end)
        self.store.put(current)
        current = current.set_coverage(report.coverage)
        self.store.put(current)
        if sink.artifacts:
            current = current.add_raw_artifacts([a.id for a in sink.artifacts])
            self.store.put(current)
        current = current.finish(terminal_status(report), at=end)
        self.store.put(current)
        return current, sink.artifacts
