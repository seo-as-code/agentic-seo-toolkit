"""ADR-037: opt-in idempotent storage write (``put_idempotent``). ``put`` stays unchanged."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from agentic_seo.models import (
    Collection,
    Provenance,
    RawArtifact,
    Source,
    TransformationStep,
    semantically_equal,
)
from agentic_seo.models.enums import AcquisitionOutcome, CollectionMode, CollectionStatus, ProducerType, SourceType
from agentic_seo.storage.filesystem import (
    FilesystemRepository,
    IdempotencyConflictError,
    IntegrityError,
    RevisionConflictError,
)

T0 = datetime(2026, 9, 30, 9, 0, tzinfo=UTC)


def step(executed_at: datetime = T0, **changes: object) -> TransformationStep:
    data: dict[str, object] = {
        "step_id": "step_fixed",
        "producer_type": ProducerType.NORMALIZER,
        "producer_id": "normalizers.test",
        "producer_version": "1.0.0",
        "input_ids": ["raw_1"],
        "parameters": {"b": 2, "a": 1},
        "executed_at": executed_at,
    }
    data.update(changes)
    return TransformationStep.model_validate(data)


def collection(**changes: object) -> Collection:
    data: dict[str, object] = {
        "id": "col_idem",
        "project_id": "prj_idem",
        "source_id": "fixture_source",
        "capability_id": "fixture.capability",
        "mode": CollectionMode.PULL_API,
        "requested_at": T0,
        "request": {"z": 1, "a": [1, 2]},
    }
    data.update(changes)
    return Collection.model_validate(data)


@pytest.fixture
def repo(tmp_path: Path) -> FilesystemRepository:
    return FilesystemRepository(tmp_path, "prj_idem")


def lines(repo: FilesystemRepository, model: type[Source], entity_id: str) -> list[str]:
    path = repo.root / "objects" / model.__name__ / f"{entity_id}.jsonl"
    return path.read_text(encoding="utf-8").splitlines()


def test_unknown_id_revision_1_is_a_normal_put(repo: FilesystemRepository) -> None:
    source = Source(id="fixture_source", name="Fixture", source_type=SourceType.FIXTURE)
    assert repo.put_idempotent(source) == source.id
    assert repo.get(Source, source.id) == source
    assert repo.revisions(Source, source.id) == 1


def test_identical_existing_revision_is_a_no_op(repo: FilesystemRepository) -> None:
    source = Source(id="fixture_source", name="Fixture", source_type=SourceType.FIXTURE)
    repo.put(source)
    before = lines(repo, Source, source.id)
    assert repo.put_idempotent(source) == source.id
    assert lines(repo, Source, source.id) == before  # nothing appended, nothing rewritten


def test_different_content_for_existing_revision_is_a_conflict(repo: FilesystemRepository) -> None:
    source = Source(id="fixture_source", name="Fixture", source_type=SourceType.FIXTURE)
    repo.put(source)
    with pytest.raises(IdempotencyConflictError, match="different content"):
        repo.put_idempotent(source.model_copy(update={"name": "Changed"}))
    assert issubclass(IdempotencyConflictError, IntegrityError)
    assert repo.get(Source, source.id) == source


def test_next_revision_delegates_to_put(repo: FilesystemRepository) -> None:
    col = collection()
    repo.put_idempotent(col)
    started = col.start(at=T0)
    repo.put_idempotent(started)  # revision == last + 1 → normal put (lifecycle checks apply)
    assert repo.revisions(Collection, col.id) == 2
    illegal = started.new_revision(status=CollectionStatus.REQUESTED, started_at=None)
    with pytest.raises(Exception, match="illegal transition"):
        repo.put_idempotent(illegal)


def test_other_revisions_keep_revision_conflict_semantics(repo: FilesystemRepository) -> None:
    col = collection()
    repo.put(col)
    with pytest.raises(RevisionConflictError):
        repo.put_idempotent(col.start(at=T0).new_revision())  # revision 3 while last is 1


def test_put_contract_is_unchanged(repo: FilesystemRepository) -> None:
    source = Source(id="fixture_source", name="Fixture", source_type=SourceType.FIXTURE)
    repo.put(source)
    with pytest.raises(RevisionConflictError):
        repo.put(source)  # same revision again: still an error for put()


def test_only_execution_metadata_is_ignored() -> None:
    base = Provenance(source_ids=["s"], steps=[step()])
    later = Provenance(source_ids=["s"], steps=[step(executed_at=T0 + timedelta(hours=3))])
    assert base != later
    assert semantically_equal(base, later)  # executed_at differs only
    for changed in (
        step(step_id="step_other"),
        step(producer_version="2.0.0"),
        step(input_ids=["raw_2"]),
        step(parameters={"a": 1, "b": 3}),
    ):
        assert not semantically_equal(base, Provenance(source_ids=["s"], steps=[changed]))
    reordered = Provenance(source_ids=["s"], steps=[step(parameters={"a": 1, "b": 2})])
    assert semantically_equal(base, reordered)  # dict key order is not content


def test_executed_at_difference_is_a_no_op_in_storage(repo: FilesystemRepository, tmp_path: Path) -> None:
    col = collection()
    repo.put(col)
    started = col.start(at=T0)
    repo.put(started)
    content = b"raw"
    raw = repo.ingest_bytes(content, collection=started, original_name="x.txt", acquired_at=T0)
    repo.put(raw)
    rerun = raw.model_copy(
        update={
            "provenance": raw.provenance.model_copy(
                update={
                    "steps": [
                        s.model_copy(update={"executed_at": T0 + timedelta(days=1)}) for s in raw.provenance.steps
                    ]
                }
            )
        }
    )
    assert repo.put_idempotent(rerun) == raw.id  # identical except execution metadata
    attempted = started.record_attempt(AcquisitionOutcome.OK, at=T0)
    repo.put(attempted)
    listed = attempted.add_raw_artifacts([raw.id])
    repo.put(listed)
    repo.put(listed.finish(CollectionStatus.COMPLETE, at=T0))
    # after the collection finished, re-putting the identical raw is still a no-op (checked before lifecycle)
    assert repo.put_idempotent(raw) == raw.id
    assert repo.revisions(RawArtifact, raw.id) == 1


def test_stored_line_is_revalidated_before_comparison(repo: FilesystemRepository) -> None:
    source = Source(id="fixture_source", name="Fixture", source_type=SourceType.FIXTURE)
    repo.put(source)
    path = repo.root / "objects" / "Source" / "fixture_source.jsonl"
    path.write_text(path.read_text(encoding="utf-8").replace('"name":"Fixture"', '"name":""'), encoding="utf-8")
    with pytest.raises(Exception, match="name"):  # the stored line no longer validates
        repo.put_idempotent(source)
