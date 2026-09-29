"""Minimal filesystem storage (spec §19, ADR-009, ADR-019, ADR-022, ADR-033, ADR-034).

Layout under ``<storage.path>/<project_id>/``::

    objects/<ModelName>/<id>.jsonl                  one line per revision, append-only (all entities)
    collections/<collection_id>/raw/<sha256><ext>   immutable raw artifacts of an acquisition
    runs/<run_id>/state.json                        WorkflowState of an analysis run

Raw data belongs to a Collection (acquisition), never to a Run (analysis): one Collection can
feed many Runs without duplicating its raw artifacts (ADR-033).

Acquisition rules enforced here (ADR-034), because they need other stored objects:

- a repository serves exactly one project: a Collection of another project cannot be stored
  or read, and a RawArtifact can only be stored under an existing Collection of this project
  (``RawArtifact → collection_id → Collection.project_id``);
- a Collection is created ``requested``; each later revision must be a legal lifecycle step
  (``check_collection_revision``) and the raw artifacts it lists must belong to it;
- raw bytes are written, and RawArtifacts stored, only while their Collection is ``acquiring``;
- a RawArtifact is immutable (revision 1 only) and its file must sit under its Collection's
  ``raw/`` directory with the declared hash and size.

Deduplication (ADR-034): identical bytes inside one Collection share one physical file
(``<sha256><ext>``) but every acquisition keeps its own RawArtifact. Nothing is merged across
Collections; ``find_collections_by_fingerprint`` and ``find_raw_artifacts_by_hash`` only
*recognise* repeated requests and identical content.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import uuid
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from pathlib import Path, PurePath
from typing import Any, TypeVar
from urllib.parse import urlparse
from urllib.request import url2pathname

from agentic_seo.models import (
    Collection,
    EntityModel,
    Provenance,
    RawArtifact,
    TransformationStep,
    WorkflowState,
    check_collection_revision,
    new_id,
    semantically_equal,
    utc_now,
)
from agentic_seo.models.enums import CollectionStatus, ProducerType

E = TypeVar("E", bound=EntityModel)

FIXTURE_PRODUCER_ID = "fixture"
FIXTURE_PRODUCER_VERSION = "0.1.0"

_SUFFIX_RE = re.compile(r"^(\.[A-Za-z0-9_-]{1,16})?$")


class StorageError(Exception):
    pass


class NotFoundError(StorageError, KeyError):
    pass


class RevisionConflictError(StorageError):
    pass


class ProjectIsolationError(StorageError):
    """An object of another project was written to, or read from, this project's store."""


class LifecycleError(StorageError):
    """A Collection revision or a raw write breaks the acquisition lifecycle (ADR-034)."""


class IntegrityError(StorageError):
    """Raw bytes on disk do not match the RawArtifact's hash, size or location."""


class IdempotencyConflictError(IntegrityError):
    """An idempotent write found the same id and revision stored with different content (ADR-037)."""


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_uri_to_path(uri: str) -> Path:
    parsed = urlparse(uri)
    if parsed.scheme != "file":
        raise StorageError(f"not a file URI: {uri!r}")
    path = url2pathname(parsed.path)
    if parsed.netloc:
        path = f"//{parsed.netloc}{path}"
    return Path(path)


class FilesystemRepository:
    """Append-only entity store for one project. Conforms to ``protocols.Repository``."""

    def __init__(self, storage_path: Path, project_id: str) -> None:
        if not project_id or any(c in project_id for c in "/\\.:"):
            raise ValueError(f"invalid project_id for a storage path: {project_id!r}")
        self.root = Path(storage_path) / project_id
        self.project_id = project_id

    # -- entities ---------------------------------------------------------------------

    def _object_path(self, model: type[EntityModel], entity_id: str) -> Path:
        if any(c in entity_id for c in "/\\:") or entity_id.startswith("."):
            raise ValueError(f"invalid entity id for a storage path: {entity_id!r}")
        return self.root / "objects" / model.__name__ / f"{entity_id}.jsonl"

    def _read_lines(self, path: Path) -> list[str]:
        if not path.is_file():
            return []
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def put(self, obj: EntityModel) -> str:
        """Append a revision. It must be exactly ``last + 1`` (or ``1`` for a new entity)."""
        path = self._object_path(type(obj), obj.id)
        existing = self._read_lines(path)
        expected = len(existing) + 1
        if obj.revision != expected:
            raise RevisionConflictError(
                f"{type(obj).__name__} {obj.id}: got revision {obj.revision}, expected {expected}"
            )
        if isinstance(obj, Collection):
            previous = Collection.model_validate_json(existing[-1]) if existing else None
            self._check_collection_put(obj, previous)
        elif isinstance(obj, RawArtifact):
            self._check_raw_artifact_put(obj)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(obj.model_dump_json() + "\n")
        return obj.id

    def put_idempotent(self, obj: EntityModel) -> str:
        """Opt-in idempotent write for deterministic producers (ADR-037). ``put`` is unchanged.

        - ``obj.revision`` not stored yet and equal to ``last + 1`` (``1`` for an unknown id) →
          normal ``put`` (all checks, append-only);
        - ``obj.revision`` already stored → the stored line is re-validated into the model and
          compared with ``semantically_equal`` (only execution metadata such as
          ``TransformationStep.executed_at`` is ignored): equal → no-op; different →
          ``IdempotencyConflictError``;
        - anything else → ``RevisionConflictError``, as ``put``.
        """
        existing = self._read_lines(self._object_path(type(obj), obj.id))
        if 1 <= obj.revision <= len(existing):
            stored = type(obj).model_validate_json(existing[obj.revision - 1])
            if stored.revision != obj.revision:
                raise StorageError(f"{type(obj).__name__} {obj.id}: stored line holds revision {stored.revision}")
            if semantically_equal(stored, obj):
                return obj.id
            raise IdempotencyConflictError(
                f"{type(obj).__name__} {obj.id} revision {obj.revision} already exists with different content"
            )
        return self.put(obj)

    def get(self, model: type[E], id: str, revision: int | None = None) -> E:
        lines = self._read_lines(self._object_path(model, id))
        if not lines:
            raise NotFoundError(f"{model.__name__} {id} not found")
        if revision is None:
            line = lines[-1]
        elif 1 <= revision <= len(lines):
            line = lines[revision - 1]
        else:
            raise NotFoundError(f"{model.__name__} {id} has no revision {revision}")
        obj = model.model_validate_json(line)
        if revision is not None and obj.revision != revision:
            raise StorageError(f"{model.__name__} {id}: stored line {revision} holds revision {obj.revision}")
        if isinstance(obj, Collection) and obj.project_id != self.project_id:
            raise ProjectIsolationError(f"collection {obj.id} belongs to project {obj.project_id}")
        if isinstance(obj, RawArtifact):
            self._owned_raw_path(obj)
        return obj

    def get_many(self, model: type[E], ids: Sequence[str]) -> list[E]:
        return [self.get(model, entity_id) for entity_id in ids]

    def revisions(self, model: type[EntityModel], id: str) -> int:
        return len(self._read_lines(self._object_path(model, id)))

    def iter_latest(self, model: type[E]) -> Iterator[E]:
        """Latest revision of every stored entity of ``model``, in id order."""
        folder = self.root / "objects" / model.__name__
        if not folder.is_dir():
            return
        for path in sorted(folder.glob("*.jsonl")):
            yield self.get(model, path.stem)

    # -- acquisition checks (ADR-034) ----------------------------------------------------

    def _check_collection_put(self, collection: Collection, previous: Collection | None) -> None:
        if collection.project_id != self.project_id:
            raise ProjectIsolationError(f"collection {collection.id} belongs to project {collection.project_id}")
        if previous is None:
            if collection.status is not CollectionStatus.REQUESTED:
                raise LifecycleError(
                    f"collection {collection.id}: revision 1 must be 'requested', got {collection.status.value!r}"
                )
            return
        try:
            check_collection_revision(previous, collection)
        except ValueError as exc:
            raise LifecycleError(str(exc)) from exc
        for raw_id in collection.raw_artifact_ids[len(previous.raw_artifact_ids) :]:
            try:
                raw = self.get(RawArtifact, raw_id)
            except NotFoundError as exc:
                raise LifecycleError(f"collection {collection.id} lists unknown raw artifact {raw_id}") from exc
            if raw.collection_id != collection.id:
                raise LifecycleError(
                    f"collection {collection.id} lists raw artifact {raw_id} of collection {raw.collection_id}"
                )

    def _acquiring_collection(self, collection_id: str) -> Collection:
        """The stored Collection, which must belong to this project and be ``acquiring``."""
        try:
            stored = self.get(Collection, collection_id)
        except NotFoundError as exc:
            raise LifecycleError(f"collection {collection_id} is not stored in project {self.project_id}") from exc
        if stored.status is not CollectionStatus.ACQUIRING:
            raise LifecycleError(
                f"collection {collection_id} is {stored.status.value!r}; raw data is only accepted while 'acquiring'"
            )
        return stored

    def _check_raw_artifact_put(self, artifact: RawArtifact) -> None:
        if artifact.revision != 1:
            raise LifecycleError(f"RawArtifact {artifact.id} is immutable")
        collection = self._acquiring_collection(artifact.collection_id)
        if artifact.source_id != collection.source_id:
            raise LifecycleError(
                f"RawArtifact {artifact.id} source_id {artifact.source_id} differs from "
                f"its collection's {collection.source_id}"
            )
        path = self._owned_raw_path(artifact)
        if not path.is_file():
            raise IntegrityError(f"raw file for {artifact.id} is missing: {path}")
        if path.stat().st_size != artifact.size_bytes or sha256_file(path) != artifact.raw_hash:
            raise IntegrityError(f"raw file for {artifact.id} does not match its hash or size")

    # -- raw data -----------------------------------------------------------------------

    def collection_raw_dir(self, collection_id: str) -> Path:
        if any(c in collection_id for c in "/\\:") or collection_id.startswith("."):
            raise ValueError(f"invalid collection id for a storage path: {collection_id!r}")
        return self.root / "collections" / collection_id / "raw"

    def _owned_raw_path(self, artifact: RawArtifact) -> Path:
        """The raw file path, checked to lie under this project's ``collections/<id>/raw/``."""
        path = file_uri_to_path(artifact.raw_location).resolve()
        raw_dir = self.collection_raw_dir(artifact.collection_id).resolve()
        if path.parent != raw_dir:
            raise ProjectIsolationError(
                f"RawArtifact {artifact.id} is not stored under collection {artifact.collection_id} "
                f"of project {self.project_id}"
            )
        if not path.name.startswith(artifact.raw_hash):
            raise IntegrityError(f"RawArtifact {artifact.id}: file name does not carry its hash")
        return path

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
        producer_id: str = FIXTURE_PRODUCER_ID,
        producer_version: str = FIXTURE_PRODUCER_VERSION,
    ) -> RawArtifact:
        """Write ``content`` to ``collections/<collection_id>/raw/<sha256><ext>`` as a RawArtifact.

        ``<ext>`` is ``suffix`` if given, else the suffix of ``original_name`` (none if neither).
        ``acquired_at`` is when the bytes were received (defaults to now). Does not persist the
        RawArtifact; the caller does ``put``.
        """
        if suffix is not None:
            if not suffix or not _SUFFIX_RE.match(suffix):
                raise StorageError(f"unsupported raw file extension {suffix!r}")
        else:
            suffix = self._suffix(original_name)
        digest = sha256_bytes(content)

        def write(target: Path) -> None:
            target.write_bytes(content)

        return self._store_raw(
            collection,
            digest=digest,
            suffix=suffix,
            write=write,
            original_name=original_name,
            content_type=content_type,
            acquired_at=acquired_at,
            metadata=metadata,
            producer_id=producer_id,
            producer_version=producer_version,
        )

    def ingest_file(
        self,
        path: Path,
        *,
        collection: Collection,
        content_type: str | None = None,
        producer_id: str = FIXTURE_PRODUCER_ID,
        producer_version: str = FIXTURE_PRODUCER_VERSION,
    ) -> RawArtifact:
        """Copy a file into ``collections/<collection_id>/raw/<sha256><ext>`` as a RawArtifact.

        Records the acquisition as a ``collector`` step (spec §33.5). The RawArtifact belongs
        to ``collection`` and carries no run. Does not persist it; the caller does ``put``.
        """
        path = Path(path)
        self._check_collection_project(collection)
        suffix = self._suffix(path.name)
        digest = sha256_file(path)

        def write(target: Path) -> None:
            shutil.copyfile(path, target)

        return self._store_raw(
            collection,
            digest=digest,
            suffix=suffix,
            write=write,
            original_name=path.name,
            content_type=content_type,
            producer_id=producer_id,
            producer_version=producer_version,
        )

    def read_raw_bytes(self, artifact: RawArtifact) -> bytes:
        """Raw content of ``artifact``, verified against its hash and size."""
        path = self._owned_raw_path(artifact)
        if not path.is_file():
            raise IntegrityError(f"raw file for {artifact.id} is missing: {path}")
        content = path.read_bytes()
        if len(content) != artifact.size_bytes or sha256_bytes(content) != artifact.raw_hash:
            raise IntegrityError(f"raw file for {artifact.id} does not match its hash or size")
        return content

    @staticmethod
    def raw_path(artifact: RawArtifact) -> Path:
        return file_uri_to_path(artifact.raw_location)

    def _check_collection_project(self, collection: Collection) -> None:
        if collection.project_id != self.project_id:
            raise ProjectIsolationError(f"collection {collection.id} belongs to project {collection.project_id}")

    @staticmethod
    def _suffix(original_name: str | None) -> str:
        if original_name is None:
            return ""
        if PurePath(original_name).name != original_name:
            raise StorageError(f"original_name must be a bare file name, got {original_name!r}")
        suffix = PurePath(original_name).suffix
        if not _SUFFIX_RE.match(suffix):
            raise StorageError(f"unsupported raw file extension {suffix!r}")
        return suffix

    def _store_raw(
        self,
        collection: Collection,
        *,
        digest: str,
        suffix: str,
        write: Callable[[Path], None],
        original_name: str | None,
        content_type: str | None,
        producer_id: str,
        producer_version: str,
        acquired_at: datetime | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> RawArtifact:
        self._check_collection_project(collection)
        stored = self._acquiring_collection(collection.id)
        raw_dir = self.collection_raw_dir(stored.id)
        raw_dir.mkdir(parents=True, exist_ok=True)
        target = raw_dir / f"{digest}{suffix}"
        if target.exists():
            # same bytes already acquired in this collection: share the file, keep a new RawArtifact
            if sha256_file(target) != digest:
                raise IntegrityError(f"raw file {target} exists with different content")
        else:
            tmp = raw_dir / f".tmp_{uuid.uuid4().hex[:16]}"  # short: Windows path length limit
            write(tmp)
            if sha256_file(tmp) != digest:
                tmp.unlink()
                raise IntegrityError(f"raw content changed while writing {target.name}")
            os.replace(tmp, target)

        raw_id = new_id("raw")
        step = TransformationStep(
            step_id=new_id("step"),
            producer_type=ProducerType.COLLECTOR,
            producer_id=producer_id,
            producer_version=producer_version,
            input_ids=[stored.id],
            input_hash=digest,
            output_ids=[raw_id],
            parameters={"original_name": original_name} if original_name else {},
            executed_at=acquired_at or utc_now(),
        )
        return RawArtifact(
            id=raw_id,
            collection_id=stored.id,
            source_id=stored.source_id,
            raw_location=target.resolve().as_uri(),
            raw_hash=digest,
            acquired_at=step.executed_at,
            content_type=content_type,
            original_name=original_name,
            size_bytes=target.stat().st_size,
            metadata=dict(metadata or {}),
            provenance=Provenance(
                source_ids=[stored.source_id],
                collection_ids=[stored.id],
                raw_artifact_ids=[raw_id],
                run_id=None,
                steps=[step],
            ),
        )

    # -- recognition, never merging (ADR-034) ---------------------------------------------

    def raw_artifacts_of(self, collection_id: str) -> list[RawArtifact]:
        """RawArtifacts whose authoritative link ``collection_id`` points to this Collection."""
        found = [r for r in self.iter_latest(RawArtifact) if r.collection_id == collection_id]
        return sorted(found, key=lambda r: (r.acquired_at, r.id))

    def find_collections_by_fingerprint(self, request_fingerprint: str) -> list[Collection]:
        """Collections of this project that made the same request. Recognition only: never merged."""
        found = [c for c in self.iter_latest(Collection) if c.request_fingerprint == request_fingerprint]
        return sorted(found, key=lambda c: (c.requested_at, c.id))

    def find_raw_artifacts_by_hash(self, raw_hash: str) -> list[RawArtifact]:
        """RawArtifacts of this project with identical content. Each keeps its own provenance."""
        found = [r for r in self.iter_latest(RawArtifact) if r.raw_hash == raw_hash]
        return sorted(found, key=lambda r: (r.acquired_at, r.id))

    # -- workflow state -----------------------------------------------------------------

    def save_state(self, state: WorkflowState) -> Path:
        path = self.root / "runs" / state.run_id / "state.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load_state(self, run_id: str) -> WorkflowState:
        path = self.root / "runs" / run_id / "state.json"
        if not path.is_file():
            raise NotFoundError(f"no state for run {run_id}")
        return WorkflowState.model_validate(json.loads(path.read_text(encoding="utf-8")))
