"""Phase 1B.1.1-1B.1.3: acquisition infrastructure (ADR-025, ADR-028, ADR-033, ADR-034).

Source -> Collection -> RawArtifact with lifecycle, attempts, request fingerprint, raw hash,
storage layout, project isolation, provenance, append-only revisions and idempotency
recognition. Synthetic fixtures only; no network, no credentials. Type-checked by mypy.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from agentic_seo.models import (
    AgenticBaseModel,
    Collection,
    CollectionAttempt,
    Evidence,
    Period,
    Project,
    RawArtifact,
    Run,
    Source,
    TransformationStep,
    WorkflowState,
    compose_provenance,
    compute_request_fingerprint,
    new_id,
    utc_now,
)
from agentic_seo.models.collection import (
    ALLOWED_TRANSITIONS,
    IMMUTABLE_FIELDS,
    TERMINAL_STATUSES,
    ImportCatalogRef,
    ImportEvidence,
    ImportMetadataEntry,
    ImportMetadataEnvelope,
    ImportMetadataGroup,
    check_collection_revision,
)
from agentic_seo.models.enums import (
    AcquisitionOutcome,
    CollectionMode,
    CollectionStatus,
    EvidenceNature,
    ImportEntryBasis,
    ImportEntryState,
    ProducerType,
    SourceType,
)
from agentic_seo.reports.assembler import ReportAssembler, ReportIntegrityError, build_audit_report
from agentic_seo.storage.filesystem import (
    FilesystemRepository,
    IntegrityError,
    LifecycleError,
    ProjectIsolationError,
    StorageError,
    sha256_bytes,
)

SCHEMAS = Path(__file__).resolve().parents[1] / "docs" / "schemas"
PROJECT_A = "prj_a"
PROJECT_B = "prj_b"
SOURCE_ID = "fixture_source"
CAPABILITY_ID = "fixture.capability"
MODE = CollectionMode.PULL_API
REQUEST: dict[str, object] = {"endpoint": "fixture/v1", "locale": "es-ES", "items": ["a", "b"], "limit": 10}
T0 = datetime(2026, 9, 1, 10, 0, tzinfo=UTC)
PAYLOAD = json.dumps({"rows": [{"url": "https://example.com/", "value": 1}]}).encode("utf-8")


def make_collection(project_id: str = PROJECT_A, **changes: object) -> Collection:
    data: dict[str, object] = {
        "id": new_id("col"),
        "project_id": project_id,
        "source_id": SOURCE_ID,
        "capability_id": CAPABILITY_ID,
        "mode": MODE,
        "requested_at": T0,
        "request": dict(REQUEST),
    }
    data.update(changes)
    return Collection.model_validate(data)


def acquiring(repo: FilesystemRepository, collection: Collection | None = None) -> Collection:
    """Store a new collection (revision 1, requested) and start it (revision 2, acquiring)."""
    col = collection or make_collection(repo.project_id)
    repo.put(col)
    started = col.start(at=T0 + timedelta(seconds=1))
    repo.put(started)
    return started


def acquire(repo: FilesystemRepository, col: Collection, content: bytes = PAYLOAD) -> RawArtifact:
    raw = repo.ingest_bytes(content, collection=col, original_name="page.json", content_type="application/json")
    repo.put(raw)
    return raw


def complete(repo: FilesystemRepository, col: Collection, raws: list[RawArtifact]) -> Collection:
    col = col.record_attempt(AcquisitionOutcome.OK, at=T0 + timedelta(seconds=2))
    repo.put(col)
    if raws:
        col = col.add_raw_artifacts([r.id for r in raws])
        repo.put(col)
    col = col.finish(CollectionStatus.COMPLETE, at=T0 + timedelta(seconds=3))
    repo.put(col)
    return col


@pytest.fixture
def repo(tmp_path: Path) -> FilesystemRepository:
    return FilesystemRepository(tmp_path / "data", PROJECT_A)


# -- Collection model ---------------------------------------------------------------------


def test_collection_valid_creation_defaults_to_requested() -> None:
    col = make_collection()
    assert col.status is CollectionStatus.REQUESTED
    assert col.revision == 1
    assert col.attempts == [] and col.raw_artifact_ids == []
    assert col.started_at is None and col.finished_at is None
    assert col.request_fingerprint == compute_request_fingerprint(SOURCE_ID, CAPABILITY_ID, MODE, col.request)


@pytest.mark.parametrize("field", ["project_id", "source_id", "capability_id"])
def test_collection_requires_identity_fields(field: str) -> None:
    with pytest.raises(ValidationError):
        make_collection(**{field: ""})


def test_collection_request_must_be_json_serialisable() -> None:
    with pytest.raises(ValidationError):
        make_collection(request={"when": object()})


def test_collection_rejects_a_fingerprint_that_does_not_match_its_request() -> None:
    with pytest.raises(ValidationError, match="request_fingerprint"):
        make_collection(request_fingerprint="0" * 64)


def test_request_fingerprint_is_canonical_and_discriminating() -> None:
    reordered = {"limit": 10, "items": ["a", "b"], "locale": "es-ES", "endpoint": "fixture/v1"}
    assert make_collection(request=reordered).request_fingerprint == make_collection().request_fingerprint
    other_request = {**REQUEST, "locale": "en-GB"}
    assert make_collection(request=other_request).request_fingerprint != make_collection().request_fingerprint
    assert (
        make_collection(capability_id="other.capability").request_fingerprint != make_collection().request_fingerprint
    )
    # timestamps and project are not part of the fingerprint
    later = make_collection(requested_at=T0 + timedelta(days=1), project_id=PROJECT_B)
    assert later.request_fingerprint == make_collection().request_fingerprint


def test_collection_serialisation_round_trip() -> None:
    col = make_collection().start(at=T0).record_attempt(AcquisitionOutcome.TIMEOUT, message="retry", at=T0)
    assert Collection.model_validate_json(col.model_dump_json()) == col
    assert Collection.model_validate(json.loads(col.model_dump_json())) == col


def test_collection_has_no_provenance_field() -> None:
    # ADR-034 / COLLECTOR_ARCHITECTURE §5.1: the Collection is the anchor, not a derived object
    assert "provenance" not in Collection.model_fields


# -- lifecycle ----------------------------------------------------------------------------


def test_collection_status_values_follow_adr_028() -> None:
    assert {s.value for s in CollectionStatus} == {
        "requested",
        "acquiring",
        "complete",
        "partial",
        "failed",
        "not_attempted",
    }
    assert "empty" not in {s.value for s in CollectionStatus}
    assert AcquisitionOutcome.OK_EMPTY.value == "ok_empty"


def test_status_outcome_and_availability_stay_separate_concepts() -> None:
    assert not ({s.value for s in CollectionStatus} & {o.value for o in AcquisitionOutcome})
    assert "outcome" not in Collection.model_fields  # outcome lives on each attempt
    assert "status" not in CollectionAttempt.model_fields
    import agentic_seo.models.enums as enums

    assert not hasattr(enums, "DataAvailability")  # deferred to Observation (ADR-034)


def test_happy_path_requested_acquiring_complete() -> None:
    col = make_collection()
    started = col.start(at=T0 + timedelta(seconds=1))
    attempted = started.record_attempt(AcquisitionOutcome.OK, at=T0 + timedelta(seconds=2))
    listed = attempted.add_raw_artifacts(["raw_1", "raw_2"])
    done = listed.finish(CollectionStatus.COMPLETE, at=T0 + timedelta(seconds=3))
    assert [c.status for c in (col, started, done)] == [
        CollectionStatus.REQUESTED,
        CollectionStatus.ACQUIRING,
        CollectionStatus.COMPLETE,
    ]
    assert done.revision == 5
    assert done.id == col.id


def test_empty_response_is_complete_with_ok_empty_outcome() -> None:
    col = make_collection().start(at=T0).record_attempt(AcquisitionOutcome.OK_EMPTY, at=T0)
    done = col.finish(CollectionStatus.COMPLETE, at=T0)
    assert done.status is CollectionStatus.COMPLETE
    assert done.raw_artifact_ids == []
    assert done.attempts[-1].outcome is AcquisitionOutcome.OK_EMPTY


def test_retries_are_attempts_inside_the_same_collection() -> None:
    col = make_collection().start(at=T0)
    col = col.record_attempt(AcquisitionOutcome.RATE_LIMITED, message="429", at=T0)
    col = col.record_attempt(AcquisitionOutcome.TIMEOUT, at=T0)
    col = col.record_attempt(AcquisitionOutcome.OK, at=T0)
    done = col.finish(CollectionStatus.COMPLETE, at=T0)
    assert [a.attempt for a in done.attempts] == [1, 2, 3]
    assert [a.outcome for a in done.attempts] == [
        AcquisitionOutcome.RATE_LIMITED,
        AcquisitionOutcome.TIMEOUT,
        AcquisitionOutcome.OK,
    ]
    assert done.id == col.id and done.revision == 6  # retries are revisions of the same Collection


def test_not_attempted_goes_straight_from_requested() -> None:
    done = make_collection().finish(CollectionStatus.NOT_ATTEMPTED, at=T0)
    assert done.status is CollectionStatus.NOT_ATTEMPTED
    assert done.attempts == [] and done.started_at is None


@pytest.mark.parametrize(
    ("last", "status"),
    [
        (AcquisitionOutcome.TIMEOUT, CollectionStatus.COMPLETE),
        (AcquisitionOutcome.OK, CollectionStatus.FAILED),
    ],
)
def test_terminal_status_must_agree_with_last_attempt(last: AcquisitionOutcome, status: CollectionStatus) -> None:
    col = make_collection().start(at=T0).record_attempt(last, at=T0)
    with pytest.raises(ValidationError):
        col.finish(status, at=T0)


def test_partial_and_failed_are_terminal() -> None:
    base = make_collection().start(at=T0).record_attempt(AcquisitionOutcome.SOURCE_UNAVAILABLE, at=T0)
    failed = base.finish(CollectionStatus.FAILED, at=T0)
    partial = base.finish(CollectionStatus.PARTIAL, at=T0)
    for terminal in (failed, partial):
        reopened = terminal.new_revision(status=CollectionStatus.ACQUIRING, finished_at=None)
        with pytest.raises(ValueError, match="illegal transition"):
            check_collection_revision(terminal, reopened)
    assert frozenset(s for s, targets in ALLOWED_TRANSITIONS.items() if not targets) == TERMINAL_STATUSES


def test_terminal_status_without_attempt_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least one attempt"):
        make_collection().start(at=T0).finish(CollectionStatus.COMPLETE, at=T0)


def test_illegal_transitions_are_rejected() -> None:
    col = make_collection()
    with pytest.raises(ValueError, match="illegal transition"):
        col._advance(
            status=CollectionStatus.COMPLETE,
            started_at=T0,
            finished_at=T0,
            attempts=[CollectionAttempt(attempt=1, at=T0, outcome=AcquisitionOutcome.OK)],
        )
    with pytest.raises(ValueError, match="terminal status"):
        col.start(at=T0).finish(CollectionStatus.ACQUIRING)


def test_acquisition_identity_is_immutable_across_revisions() -> None:
    col = make_collection().start(at=T0)
    moved = col.new_revision(
        capability_id="other.capability",
        request_fingerprint=compute_request_fingerprint(SOURCE_ID, "other.capability", MODE, col.request),
    )
    with pytest.raises(ValueError, match="capability_id is immutable"):
        check_collection_revision(col, moved)


def test_attempts_and_raw_listing_are_append_only() -> None:
    col = make_collection().start(at=T0).record_attempt(AcquisitionOutcome.TIMEOUT, at=T0)
    rewritten = col.new_revision(attempts=[CollectionAttempt(attempt=1, at=T0, outcome=AcquisitionOutcome.OK)])
    with pytest.raises(ValueError, match="attempts are append-only"):
        check_collection_revision(col, rewritten)
    listed = col.add_raw_artifacts(["raw_1"])
    with pytest.raises(ValueError, match="raw_artifact_ids are append-only"):
        check_collection_revision(listed, listed.new_revision(raw_artifact_ids=["raw_2"]))


def test_time_order_is_validated() -> None:
    with pytest.raises(ValidationError, match="started_at must be >= requested_at"):
        make_collection().start(at=T0 - timedelta(seconds=1))


# -- Collection.mode and import_metadata (ADR-040, ADR-038 A1; SPEC-PIPE-001 C3, C4) --------------

ENVELOPE = ImportMetadataEnvelope(
    catalog=ImportCatalogRef(catalog_id="fixture.export", version="1"),
    declared_by="operator",
    entries={
        "tool_version": ImportMetadataEntry(state=ImportEntryState.KNOWN, value="1.0", basis=ImportEntryBasis.DECLARED),
        "truncation": ImportMetadataEntry(state=ImportEntryState.UNKNOWN),
        "rendering_config": ImportMetadataEntry(
            state=ImportEntryState.NOT_APPLICABLE, justification="rendering_mode is text_only"
        ),
        "extraction_config": ImportMetadataGroup(
            entries={
                "titles": ImportMetadataEntry(
                    state=ImportEntryState.KNOWN,
                    value="enabled",
                    basis=ImportEntryBasis.ARTIFACT_VERIFIED,
                    evidence=ImportEvidence(raw_artifact_id="raw_config", method="config_file"),
                ),
                "custom": ImportMetadataEntry(state=ImportEntryState.UNKNOWN),
            }
        ),
    },
)


def make_import(**changes: object) -> Collection:
    return make_collection(**{"mode": CollectionMode.IMPORT_EXPORT, "import_metadata": ENVELOPE, **changes})


def test_collection_mode_is_mandatory() -> None:
    data = make_collection().model_dump()
    del data["mode"], data["request_fingerprint"]
    with pytest.raises(ValidationError, match="mode"):
        Collection.model_validate(data)


def test_collection_modes_are_the_four_of_collector_architecture() -> None:
    assert [m.value for m in CollectionMode] == ["pull_api", "import_export", "crawl", "manual_entry"]
    with pytest.raises(ValidationError):
        make_collection(mode="scrape")


def test_mode_is_part_of_the_request_fingerprint() -> None:
    pull = make_collection(mode=CollectionMode.PULL_API)
    manual = make_collection(mode=CollectionMode.MANUAL_ENTRY)
    assert pull.request == manual.request
    assert pull.request_fingerprint != manual.request_fingerprint
    assert manual.request_fingerprint == compute_request_fingerprint(
        SOURCE_ID, CAPABILITY_ID, CollectionMode.MANUAL_ENTRY, manual.request
    )
    with pytest.raises(ValidationError, match="request_fingerprint does not match"):
        make_collection(mode=CollectionMode.MANUAL_ENTRY, request_fingerprint=pull.request_fingerprint)


def test_import_metadata_is_not_part_of_the_fingerprint() -> None:
    other = ENVELOPE.model_copy(update={"notes": "second declaration"})
    assert make_import().request_fingerprint == make_import(import_metadata=other).request_fingerprint


def test_import_metadata_exists_if_and_only_if_mode_is_import_export() -> None:
    assert make_import().import_metadata == ENVELOPE
    with pytest.raises(ValidationError, match="import_metadata is required if and only if"):
        make_collection(mode=CollectionMode.IMPORT_EXPORT)
    for mode in (CollectionMode.PULL_API, CollectionMode.CRAWL, CollectionMode.MANUAL_ENTRY):
        assert make_collection(mode=mode).import_metadata is None
        with pytest.raises(ValidationError, match="import_metadata is required if and only if"):
            make_collection(mode=mode, import_metadata=ENVELOPE)


def test_mode_and_import_metadata_are_immutable_across_revisions() -> None:
    assert {"mode", "import_metadata"} <= set(IMMUTABLE_FIELDS)
    col = make_collection().start(at=T0)
    manual = CollectionMode.MANUAL_ENTRY
    moved = col.new_revision(
        mode=manual,
        request_fingerprint=compute_request_fingerprint(SOURCE_ID, CAPABILITY_ID, manual, col.request),
    )
    with pytest.raises(ValueError, match="mode is immutable"):
        check_collection_revision(col, moved)
    imp = make_import().start(at=T0)
    corrected = imp.new_revision(import_metadata=ENVELOPE.model_copy(update={"notes": "corrected"}))
    with pytest.raises(ValueError, match="import_metadata is immutable"):
        check_collection_revision(imp, corrected)


def test_import_metadata_round_trips_with_groups() -> None:
    col = make_import()
    again = Collection.model_validate_json(col.model_dump_json())
    assert again == col
    assert again.import_metadata is not None
    group = again.import_metadata.entries["extraction_config"]
    assert isinstance(group, ImportMetadataGroup)
    assert group.entries["titles"].basis is ImportEntryBasis.ARTIFACT_VERIFIED


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"state": "known"}, "has a value if and only if it is known"),
        ({"state": "known", "value": "x"}, "has a basis if and only if it is known"),
        ({"state": "unknown", "value": "x"}, "has a value if and only if it is known"),
        ({"state": "unknown", "basis": "declared"}, "has a basis if and only if it is known"),
        ({"state": "known", "value": "x", "basis": "artifact_verified"}, "evidence if and only if"),
        (
            {"state": "known", "value": "x", "basis": "declared", "evidence": {"raw_artifact_id": "r", "method": "m"}},
            "evidence if and only if",
        ),
        ({"state": "not_applicable"}, "justification if and only if it is not_applicable"),
        ({"state": "unknown", "justification": "because"}, "justification if and only if it is not_applicable"),
        ({"state": "unknown", "comment": "extra"}, "Extra inputs are not permitted"),
    ],
)
def test_import_entry_structure_is_validated(entry: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        ImportMetadataEntry.model_validate(entry)


def test_import_envelope_structure_is_validated() -> None:
    catalog = {"catalog_id": "fixture.export", "version": "1"}
    declared = {"state": "known", "value": 1, "basis": "declared"}
    with pytest.raises(ValidationError, match="declared_by is required"):
        ImportMetadataEnvelope.model_validate({"catalog": catalog, "entries": {"limit": declared}})
    with pytest.raises(ValidationError, match="declared_by is required"):
        ImportMetadataEnvelope.model_validate({"catalog": catalog, "entries": {"group": {"entries": {"a": declared}}}})
    with pytest.raises(ValidationError, match="non-empty"):
        ImportMetadataEnvelope.model_validate({"catalog": catalog, "entries": {"": {"state": "unknown"}}})
    with pytest.raises(ValidationError):
        ImportMetadataEnvelope.model_validate({"catalog": {"catalog_id": "fixture.export"}})  # version required
    # generic level: no content entry is mandatory (the source's catalog decides, at normalization)
    assert ImportMetadataEnvelope.model_validate({"catalog": catalog}).entries == {}


def test_a_structurally_invalid_envelope_does_not_create_the_collection() -> None:
    bad = {"catalog": {"catalog_id": "fixture.export", "version": "1"}, "entries": {"x": {"state": "known"}}}
    with pytest.raises(ValidationError):
        make_collection(mode=CollectionMode.IMPORT_EXPORT, import_metadata=bad)


# -- RawArtifact + storage ------------------------------------------------------------------


def test_raw_artifact_valid_creation(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    raw = acquire(repo, col)
    assert raw.collection_id == col.id
    assert raw.source_id == SOURCE_ID
    assert raw.raw_hash == sha256_bytes(PAYLOAD)
    assert raw.content_type == "application/json"
    assert raw.size_bytes == len(PAYLOAD)
    assert raw.original_name == "page.json"
    path = repo.raw_path(raw)
    assert path.parent == (repo.root / "collections" / col.id / "raw").resolve()
    assert path.name == f"{raw.raw_hash}.json"
    assert repo.read_raw_bytes(raw) == PAYLOAD
    assert RawArtifact.model_validate_json(raw.model_dump_json()) == raw
    assert repo.get(RawArtifact, raw.id) == raw


def test_raw_artifact_without_extension_uses_bare_hash(repo: FilesystemRepository) -> None:
    raw = repo.ingest_bytes(b"abc", collection=acquiring(repo))
    assert repo.raw_path(raw).name == raw.raw_hash
    assert raw.original_name is None


@pytest.mark.parametrize("name", ["../evil.json", "sub/dir.json", "x.a very bad suffix"])
def test_raw_file_name_cannot_escape_or_be_arbitrary(repo: FilesystemRepository, name: str) -> None:
    with pytest.raises(StorageError):
        repo.ingest_bytes(b"x", collection=acquiring(repo), original_name=name)


def test_raw_artifact_provenance_is_acquisition_only(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    raw = acquire(repo, col)
    prov = raw.provenance
    assert prov.source_ids == [SOURCE_ID]
    assert prov.collection_ids == [col.id]
    assert prov.raw_artifact_ids == [raw.id]
    assert prov.run_id is None
    assert [s.producer_type for s in prov.steps] == [ProducerType.COLLECTOR]
    assert prov.steps[0].input_ids == [col.id] and prov.steps[0].output_ids == [raw.id]
    assert prov.steps[0].input_hash == raw.raw_hash
    with pytest.raises(ValidationError, match="run_id"):
        RawArtifact.model_validate({**raw.model_dump(), "provenance": {**prov.model_dump(), "run_id": "run_x"}})


def test_collection_to_multiple_raw_artifacts(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    raws = [acquire(repo, col, json.dumps({"page": i}).encode()) for i in range(3)]
    done = complete(repo, col, raws)
    assert done.raw_artifact_ids == [r.id for r in raws]
    assert {r.id for r in repo.raw_artifacts_of(col.id)} == {r.id for r in raws}
    assert len(list((repo.root / "collections" / col.id / "raw").iterdir())) == 3


def test_collection_with_zero_raw_artifacts(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    col = col.record_attempt(AcquisitionOutcome.OK_EMPTY, at=T0 + timedelta(seconds=2))
    repo.put(col)
    done = col.finish(CollectionStatus.COMPLETE, at=T0 + timedelta(seconds=3))
    repo.put(done)
    assert repo.raw_artifacts_of(col.id) == []
    assert not (repo.root / "collections" / col.id).exists()


def test_raw_lives_under_collection_never_under_run(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    raw = acquire(repo, col)
    complete(repo, col, [raw])
    run = Run(
        id=new_id("run"),
        project_id=PROJECT_A,
        started_at=utc_now(),
        period=Period(start=date(2026, 9, 1), end=date(2026, 9, 2)),
        config_snapshot_hash="h",
        code_version="0.1.0",
    )
    repo.put(run)
    repo.save_state(WorkflowState(run_id=run.id, project_id=PROJECT_A, available_collection_ids=[col.id]))
    assert (repo.root / "collections" / col.id / "raw" / f"{raw.raw_hash}.json").is_file()
    assert not (repo.root / "runs" / run.id / "raw").exists()
    assert sorted(p.name for p in (repo.root / "runs" / run.id).iterdir()) == ["state.json"]
    assert {p.name for p in repo.root.iterdir()} == {"objects", "collections", "runs"}


def test_one_collection_is_reused_by_two_runs_without_duplicating_raw(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    raw = acquire(repo, col)
    complete(repo, col, [raw])
    evidence_ids = []
    for _ in range(2):
        run_id = new_id("run")
        step = TransformationStep(
            step_id=new_id("step"),
            producer_type=ProducerType.ANALYZER,
            producer_id="fixture_analyzer",
            producer_version="0.1.0",
            input_ids=[raw.id],
            executed_at=utc_now(),
        )
        evidence = Evidence(
            id=new_id("evd"),
            nature=EvidenceNature.OBSERVATIONAL,
            origin=ProducerType.ANALYZER,
            source_id=raw.source_id,
            raw_artifact_id=raw.id,
            locator={"row": "0"},
            observed_value=1,
            provenance=compose_provenance([raw.provenance], step, run_id=run_id),
        )
        repo.put(evidence)
        evidence_ids.append(evidence.id)
        assert evidence.provenance.run_id == run_id
        assert evidence.provenance.collection_ids == [col.id]
        assert evidence.provenance.raw_artifact_ids == [raw.id]
    assert len(list(repo.iter_latest(RawArtifact))) == 1
    assert len(list((repo.root / "collections" / col.id / "raw").iterdir())) == 1
    assert repo.get(RawArtifact, raw.id).provenance.run_id is None  # the raw is untouched by runs


# -- lifecycle enforced by storage ------------------------------------------------------------


def test_storage_requires_revision_1_to_be_requested(repo: FilesystemRepository) -> None:
    started = make_collection().start(at=T0).model_copy(update={"revision": 1})
    with pytest.raises(LifecycleError, match="revision 1 must be 'requested'"):
        repo.put(started)


def test_storage_rejects_illegal_stored_transition(repo: FilesystemRepository) -> None:
    col = make_collection()
    repo.put(col)
    done = col.finish(CollectionStatus.NOT_ATTEMPTED, at=T0)
    repo.put(done)
    restarted = done.new_revision(status=CollectionStatus.ACQUIRING, started_at=T0, finished_at=None)
    with pytest.raises(LifecycleError, match="illegal transition"):
        repo.put(restarted)


def test_raw_is_only_accepted_while_acquiring(repo: FilesystemRepository) -> None:
    col = make_collection()
    repo.put(col)
    with pytest.raises(LifecycleError, match="only accepted while 'acquiring'"):
        repo.ingest_bytes(PAYLOAD, collection=col)
    started = col.start(at=T0)
    repo.put(started)
    raw = acquire(repo, started)
    done = complete(repo, started, [raw])
    with pytest.raises(LifecycleError, match="only accepted while 'acquiring'"):
        repo.ingest_bytes(b"late", collection=done)


def test_raw_ingest_requires_a_stored_collection(repo: FilesystemRepository) -> None:
    with pytest.raises(LifecycleError, match="not stored"):
        repo.ingest_bytes(PAYLOAD, collection=make_collection().start(at=T0))


def test_raw_artifact_is_immutable(repo: FilesystemRepository) -> None:
    raw = acquire(repo, acquiring(repo))
    with pytest.raises(LifecycleError, match="immutable"):
        repo.put(raw.new_revision(content_type="text/plain"))


def test_collection_cannot_list_foreign_or_unknown_raw(repo: FilesystemRepository) -> None:
    col_a = acquiring(repo)
    col_b = acquiring(repo)
    raw_b = acquire(repo, col_b)
    with pytest.raises(LifecycleError, match="of collection"):
        repo.put(col_a.add_raw_artifacts([raw_b.id]))
    with pytest.raises(LifecycleError, match="unknown raw artifact"):
        repo.put(col_a.add_raw_artifacts(["raw_missing"]))


def test_append_only_revisions_keep_history(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    raw = acquire(repo, col)
    done = complete(repo, col, [raw])
    assert repo.revisions(Collection, col.id) == 5
    history = [repo.get(Collection, col.id, revision=n).status for n in range(1, 6)]
    assert history == [
        CollectionStatus.REQUESTED,
        CollectionStatus.ACQUIRING,
        CollectionStatus.ACQUIRING,
        CollectionStatus.ACQUIRING,
        CollectionStatus.COMPLETE,
    ]
    assert repo.get(Collection, col.id) == done
    with pytest.raises(StorageError):
        repo.put(done.model_copy(update={"revision": 3}))  # cannot rewrite a past revision


def test_integrity_of_raw_bytes_is_verified(repo: FilesystemRepository) -> None:
    raw = acquire(repo, acquiring(repo))
    repo.raw_path(raw).write_bytes(b"tampered")
    with pytest.raises(IntegrityError):
        repo.read_raw_bytes(raw)


# -- project isolation --------------------------------------------------------------------


def test_collection_of_another_project_cannot_be_stored(repo: FilesystemRepository) -> None:
    with pytest.raises(ProjectIsolationError, match="belongs to project"):
        repo.put(make_collection(PROJECT_B))


def test_raw_cannot_be_ingested_into_another_projects_collection(tmp_path: Path) -> None:
    repo_a = FilesystemRepository(tmp_path / "data", PROJECT_A)
    repo_b = FilesystemRepository(tmp_path / "data", PROJECT_B)
    col_b = acquiring(repo_b)
    with pytest.raises(ProjectIsolationError, match="belongs to project"):
        repo_a.ingest_bytes(PAYLOAD, collection=col_b)
    with pytest.raises(ProjectIsolationError):
        repo_a.ingest_file(tmp_path / "missing.json", collection=col_b)


def test_raw_artifact_of_another_project_cannot_be_stored(tmp_path: Path) -> None:
    repo_a = FilesystemRepository(tmp_path / "data", PROJECT_A)
    repo_b = FilesystemRepository(tmp_path / "data", PROJECT_B)
    raw_b = acquire(repo_b, acquiring(repo_b))
    with pytest.raises(LifecycleError, match="not stored in project prj_a"):
        repo_a.put(raw_b)
    # even if project A has a collection with the same id, the bytes live in project B's tree
    same_id = acquiring(repo_a, make_collection(PROJECT_A, id=raw_b.collection_id))
    assert same_id.id == raw_b.collection_id
    with pytest.raises(ProjectIsolationError, match="not stored under collection"):
        repo_a.put(raw_b)


def test_collection_of_another_project_cannot_be_read(tmp_path: Path) -> None:
    repo_a = FilesystemRepository(tmp_path / "data", PROJECT_A)
    col_b = make_collection(PROJECT_B)
    target = repo_a.root / "objects" / "Collection" / f"{col_b.id}.jsonl"
    target.parent.mkdir(parents=True)
    target.write_text(col_b.model_dump_json() + "\n", encoding="utf-8")  # a misplaced file
    with pytest.raises(ProjectIsolationError):
        repo_a.get(Collection, col_b.id)


# -- hash and idempotency recognition ---------------------------------------------------------


def test_same_content_same_hash_different_content_different_hash() -> None:
    assert sha256_bytes(PAYLOAD) == sha256_bytes(bytes(PAYLOAD))
    assert sha256_bytes(PAYLOAD) != sha256_bytes(PAYLOAD + b" ")


def test_same_request_is_recognised_but_collections_stay_distinct(repo: FilesystemRepository) -> None:
    first = acquiring(repo)
    second = acquiring(repo)
    other = acquiring(repo, make_collection(request={**REQUEST, "limit": 20}))
    assert first.request_fingerprint == second.request_fingerprint != other.request_fingerprint
    found = repo.find_collections_by_fingerprint(first.request_fingerprint)
    assert {c.id for c in found} == {first.id, second.id}
    assert first.id != second.id


def test_same_hash_does_not_mean_same_collection(repo: FilesystemRepository) -> None:
    col_a = acquiring(repo)
    col_b = acquiring(repo)
    raw_x = acquire(repo, col_a)
    raw_y = acquire(repo, col_b)
    assert raw_x.raw_hash == raw_y.raw_hash
    assert raw_x.id != raw_y.id
    assert raw_x.collection_id != raw_y.collection_id
    assert raw_x.provenance.collection_ids == [col_a.id]
    assert raw_y.provenance.collection_ids == [col_b.id]
    assert {r.id for r in repo.find_raw_artifacts_by_hash(raw_x.raw_hash)} == {raw_x.id, raw_y.id}
    # no cross-collection merge: each acquisition keeps its own file under its own collection
    assert repo.raw_path(raw_x) != repo.raw_path(raw_y)


def test_identical_bytes_in_one_collection_share_the_file_not_the_identity(repo: FilesystemRepository) -> None:
    col = acquiring(repo)
    first = acquire(repo, col)
    again = acquire(repo, col)
    assert first.id != again.id
    assert repo.raw_path(first) == repo.raw_path(again)
    assert len(list((repo.root / "collections" / col.id / "raw").iterdir())) == 1
    assert {r.id for r in repo.raw_artifacts_of(col.id)} == {first.id, again.id}


# -- assembler coherence (ADR-034) ----------------------------------------------------------


def test_assembler_rejects_raw_not_listed_by_its_finished_collection(repo: FilesystemRepository) -> None:
    project = Project(id=PROJECT_A, name="Synthetic", domain="example.com", confidentiality="anonymized")
    repo.put(project)
    source = Source(id=SOURCE_ID, name="Fixture source", source_type=SourceType.FIXTURE)
    repo.put(source)
    run = Run(
        id=new_id("run"),
        project_id=PROJECT_A,
        started_at=utc_now(),
        period=Period(start=date(2026, 9, 1), end=date(2026, 9, 2)),
        config_snapshot_hash="h",
        code_version="0.1.0",
    )
    repo.put(run)
    col = acquiring(repo)
    listed = acquire(repo, col)
    unlisted = acquire(repo, col, b"second page")
    complete(repo, col, [listed])

    def report_for(raw_ids: list[str]) -> None:
        report = build_audit_report(
            repo,
            project_id=PROJECT_A,
            run_ids=[run.id],
            source_ids=[SOURCE_ID],
            collection_ids=[col.id],
            raw_artifact_ids=raw_ids,
            limitations=["Synthetic fixture."],
            audience="technical",
            language="es",
        )
        ReportAssembler(repo).assemble(report)

    report_for([listed.id])
    with pytest.raises(ReportIntegrityError, match="is not listed by its collection"):
        report_for([listed.id, unlisted.id])


# -- JSON Schemas -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "model",
    [
        Collection,
        CollectionAttempt,
        RawArtifact,
        ImportCatalogRef,
        ImportEvidence,
        ImportMetadataEntry,
        ImportMetadataGroup,
        ImportMetadataEnvelope,
    ],
)
def test_exported_schema_matches_model(model: type[AgenticBaseModel]) -> None:
    path = SCHEMAS / f"{model.__name__}.schema.json"
    assert path.is_file()
    assert json.loads(path.read_text(encoding="utf-8")) == model.model_json_schema()


def test_collection_schema_declares_lifecycle_fields() -> None:
    schema = Collection.model_json_schema()
    props = schema["properties"]
    for field in (
        "mode",
        "import_metadata",
        "status",
        "attempts",
        "started_at",
        "finished_at",
        "request_fingerprint",
        "raw_artifact_ids",
    ):
        assert field in props
    assert "provenance" not in props
    status_enum = schema["$defs"]["CollectionStatus"]["enum"]
    assert status_enum == ["requested", "acquiring", "complete", "partial", "failed", "not_attempted"]
