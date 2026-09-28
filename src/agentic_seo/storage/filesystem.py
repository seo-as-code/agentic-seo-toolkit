"""Minimal filesystem storage for Phase 0 (spec §19, ADR-009, ADR-019, ADR-022).

Layout under ``<storage.path>/<project_id>/``::

    objects/<ModelName>/<id>.jsonl   one line per revision, append-only (all entities)
    runs/<run_id>/raw/<sha256><ext>  immutable raw inputs
    runs/<run_id>/state.json         WorkflowState
"""

from __future__ import annotations

import hashlib
import json
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import TypeVar
from urllib.parse import urlparse
from urllib.request import url2pathname

from agentic_seo.models import (
    EntityModel,
    Provenance,
    Source,
    TransformationStep,
    WorkflowState,
    new_id,
    utc_now,
)
from agentic_seo.models.enums import ProducerType, SourceType

E = TypeVar("E", bound=EntityModel)

FIXTURE_PRODUCER_ID = "fixture"
FIXTURE_PRODUCER_VERSION = "0.1.0"


class StorageError(Exception):
    pass


class NotFoundError(StorageError, KeyError):
    pass


class RevisionConflictError(StorageError):
    pass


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
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(obj.model_dump_json() + "\n")
        return obj.id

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
        return obj

    def get_many(self, model: type[E], ids: Sequence[str]) -> list[E]:
        return [self.get(model, entity_id) for entity_id in ids]

    def revisions(self, model: type[EntityModel], id: str) -> int:
        return len(self._read_lines(self._object_path(model, id)))

    # -- raw data -----------------------------------------------------------------------

    def ingest_file(
        self,
        path: Path,
        *,
        run_id: str,
        source_type: SourceType,
        name: str,
        version: str,
        producer_id: str = FIXTURE_PRODUCER_ID,
        producer_version: str = FIXTURE_PRODUCER_VERSION,
    ) -> Source:
        """Copy a file into ``runs/<run_id>/raw/<sha256><ext>`` and describe it as a Source.

        Records the ingestion as a ``collector`` step (spec §33.5). Does not persist the
        Source; the caller does ``put`` like for any other entity.
        """
        path = Path(path)
        digest = sha256_file(path)
        raw_dir = self.root / "runs" / run_id / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        target = raw_dir / f"{digest}{path.suffix}"
        if not target.exists():
            shutil.copyfile(path, target)
        elif sha256_file(target) != digest:
            raise StorageError(f"raw file {target} exists with different content")

        source_id = new_id("src")
        step = TransformationStep(
            step_id=new_id("step"),
            producer_type=ProducerType.COLLECTOR,
            producer_id=producer_id,
            producer_version=producer_version,
            input_ids=[],
            input_hash=digest,
            output_ids=[source_id],
            parameters={"original_name": path.name},
            executed_at=utc_now(),
        )
        return Source(
            id=source_id,
            type=source_type,
            name=name,
            version=version,
            collected_at=step.executed_at,
            run_id=run_id,
            raw_location=target.resolve().as_uri(),
            raw_hash=digest,
            provenance=Provenance(source_ids=[source_id], run_id=run_id, steps=[step]),
        )

    @staticmethod
    def raw_path(source: Source) -> Path:
        return file_uri_to_path(source.raw_location)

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
