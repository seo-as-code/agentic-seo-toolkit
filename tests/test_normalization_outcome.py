"""SPEC-PIPE-001 L0: NormalizationOutcome, DiscardReason and MeasurementKind (ADR-039, ADR-040, ADR-041).

Model-level contracts only: the driver that writes the record and the storage indices are later
layers (L3, L4). Synthetic values only; no network.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from agentic_seo.models import ENTITY_MODELS, NormalizationOutcome, Provenance, TransformationStep
from agentic_seo.models.enums import DiscardReason, MeasurementKind, NormalizationOutcomeKind, ProducerType
from agentic_seo.models.normalization import EMPTY_DIGEST, digest_of_sorted, normalization_outcome_id_for

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "docs" / "schemas"
T0 = datetime(2026, 9, 1, 10, 0, tzinfo=UTC)
COLLECTION_ID = "col_fixture"
NORMALIZER_ID = "normalizers.fixture"
NORMALIZER_VERSION = "1.0.0"
OBJECT_IDS = ["obj_b", "obj_a", "obj_c"]
RAW_HASHES = ["1" * 64, "2" * 64]


def provenance(**step_changes: Any) -> Provenance:
    step = {
        "step_id": "step_fixture",
        "producer_type": ProducerType.NORMALIZER,
        "producer_id": NORMALIZER_ID,
        "producer_version": NORMALIZER_VERSION,
        "executed_at": T0,
        **step_changes,
    }
    return Provenance(
        source_ids=["fixture"],
        collection_ids=[COLLECTION_ID],
        raw_artifact_ids=["raw_1", "raw_2"],
        steps=[TransformationStep.model_validate(step)],
    )


def outcome(**changes: Any) -> NormalizationOutcome:
    data: dict[str, Any] = {
        "id": normalization_outcome_id_for(COLLECTION_ID, NORMALIZER_ID, NORMALIZER_VERSION),
        "collection_id": COLLECTION_ID,
        "normalizer_id": NORMALIZER_ID,
        "normalizer_version": NORMALIZER_VERSION,
        "outcome": NormalizationOutcomeKind.NORMALIZED,
        "object_counts": {"CrawlResource": 2, "HtmlDocument": 1},
        "discarded_units": {DiscardReason.UNIT_INCOMPLETE: 1},
        "objects_digest": digest_of_sorted(OBJECT_IDS),
        "inputs_digest": digest_of_sorted(RAW_HASHES),
        "provenance": provenance(),
    }
    data.update(changes)
    return NormalizationOutcome.model_validate(data)


def rejected(**changes: Any) -> NormalizationOutcome:
    base: dict[str, Any] = {
        "outcome": NormalizationOutcomeKind.REJECTED,
        "object_counts": {},
        "discarded_units": {},
        "objects_digest": EMPTY_DIGEST,
        "reason_codes": ["schema_not_identified"],
        "details": {"header_fingerprint": "f" * 64},
    }
    return outcome(**{**base, **changes})


# -- closed enums ----------------------------------------------------------------------------


def _measurement_kinds_in_collector_architecture() -> list[str]:
    text = (ROOT / "docs" / "COLLECTOR_ARCHITECTURE.md").read_text(encoding="utf-8")
    section = text.split("## 7.", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^\| `([a-z_]+)` \|", section, flags=re.MULTILINE)


def test_measurement_kind_is_exactly_the_13_kinds_of_section_7() -> None:
    documented = _measurement_kinds_in_collector_architecture()
    assert len(documented) == 13
    assert [k.value for k in MeasurementKind] == documented


def test_discard_reason_is_the_closed_set_of_c6() -> None:
    assert [r.value for r in DiscardReason] == [
        "unit_incomplete",
        "unit_ambiguous",
        "unit_malformed",
        "unit_invalid",
        "unit_unsupported",
    ]


def test_normalization_outcome_has_no_third_state() -> None:
    assert [k.value for k in NormalizationOutcomeKind] == ["normalized", "rejected"]


# -- NormalizationOutcome ----------------------------------------------------------------------


def test_normalized_outcome_valid_creation() -> None:
    rec = outcome()
    assert rec.revision == 1
    assert rec.reason_codes == []
    assert NormalizationOutcome in ENTITY_MODELS


def test_identity_is_deterministic_over_collection_normalizer_and_version() -> None:
    same = normalization_outcome_id_for(COLLECTION_ID, NORMALIZER_ID, NORMALIZER_VERSION)
    assert outcome().id == same
    assert normalization_outcome_id_for(COLLECTION_ID, NORMALIZER_ID, "1.0.1") != same
    assert normalization_outcome_id_for("col_other", NORMALIZER_ID, NORMALIZER_VERSION) != same
    with pytest.raises(ValidationError, match="id must be normalization_outcome_id_for"):
        outcome(id="nout_random")


def test_record_is_immutable_revision_one_only() -> None:
    with pytest.raises(ValidationError, match="revision 1 only"):
        outcome(revision=2)
    with pytest.raises(ValidationError, match="revision 1 only"):
        outcome().new_revision()


def test_zero_objects_is_a_valid_normalized_outcome() -> None:
    rec = outcome(object_counts={"CrawlResource": 0}, objects_digest=EMPTY_DIGEST, discarded_units={})
    assert sum(rec.object_counts.values()) == 0
    # every unit discarded is still `normalized`, not `rejected`
    all_discarded = outcome(object_counts={}, objects_digest=EMPTY_DIGEST, discarded_units={"unit_malformed": 7})
    assert all_discarded.outcome is NormalizationOutcomeKind.NORMALIZED


def test_objects_digest_matches_the_emitted_objects() -> None:
    with pytest.raises(ValidationError, match="empty digest if and only if"):
        outcome(object_counts={}, objects_digest=digest_of_sorted(OBJECT_IDS))
    with pytest.raises(ValidationError, match="empty digest if and only if"):
        outcome(objects_digest=EMPTY_DIGEST)
    assert digest_of_sorted(OBJECT_IDS) == digest_of_sorted(sorted(OBJECT_IDS, reverse=True))
    with pytest.raises(ValidationError):
        outcome(inputs_digest="not-a-digest")


def test_rejected_outcome_has_no_objects_discards_or_unverified_fields() -> None:
    rec = rejected()
    assert rec.outcome is NormalizationOutcomeKind.REJECTED and rec.reason_codes
    with pytest.raises(ValidationError, match="no objects, discards or unverified fields"):
        rejected(object_counts={"CrawlResource": 1}, objects_digest=digest_of_sorted(["obj_a"]))
    with pytest.raises(ValidationError, match="no objects, discards or unverified fields"):
        rejected(discarded_units={"unit_invalid": 1})
    with pytest.raises(ValidationError, match="no objects, discards or unverified fields"):
        rejected(unverified_fields={"Model": ["field"]})
    with pytest.raises(ValidationError, match="requires at least one reason code"):
        rejected(reason_codes=[])


def test_reason_codes_only_when_rejected_and_unique() -> None:
    with pytest.raises(ValidationError, match="only allowed when the outcome is 'rejected'"):
        outcome(reason_codes=["schema_not_identified"])
    with pytest.raises(ValidationError, match="unique and non-empty"):
        rejected(reason_codes=["a", "a"])


def test_counts_are_non_negative_and_discards_use_the_closed_reasons() -> None:
    with pytest.raises(ValidationError):
        outcome(object_counts={"CrawlResource": -1})
    with pytest.raises(ValidationError):
        outcome(discarded_units={"unit_missing": 1})
    assert outcome(discarded_units={"unit_ambiguous": 0}).discarded_units == {DiscardReason.UNIT_AMBIGUOUS: 0}


def test_unverified_fields_name_fields_never_values() -> None:
    rec = outcome(unverified_fields={"FixtureRow": ["ctr", "position"]})
    assert rec.unverified_fields == {"FixtureRow": ["ctr", "position"]}
    for bad in ({"FixtureRow": []}, {"FixtureRow": ["ctr", "ctr"]}, {"": ["ctr"]}, {"FixtureRow": [""]}):
        with pytest.raises(ValidationError, match="non-empty list of unique field names"):
            outcome(unverified_fields=bad)


def test_provenance_is_acquisition_provenance_of_one_normalizer_step() -> None:
    base = provenance()
    with pytest.raises(ValidationError, match="run_id must be None"):
        outcome(provenance=base.model_copy(update={"run_id": "run_1"}))
    with pytest.raises(ValidationError, match="cite exactly its collection"):
        outcome(provenance=base.model_copy(update={"collection_ids": ["col_other"]}))
    with pytest.raises(ValidationError, match="exactly one normalization step"):
        outcome(provenance=base.model_copy(update={"steps": []}))
    with pytest.raises(ValidationError, match="produced by this normalizer and version"):
        outcome(provenance=provenance(producer_version="2.0.0"))
    with pytest.raises(ValidationError, match="produced by this normalizer and version"):
        outcome(provenance=provenance(producer_type=ProducerType.COLLECTOR))


def test_round_trip_and_exported_schema() -> None:
    for rec in (outcome(), rejected()):
        assert NormalizationOutcome.model_validate_json(rec.model_dump_json()) == rec
    path = SCHEMAS / "NormalizationOutcome.schema.json"
    assert json.loads(path.read_text(encoding="utf-8")) == NormalizationOutcome.model_json_schema()
    props = NormalizationOutcome.model_json_schema()["properties"]
    assert "object_ids" not in props  # the id list lives in the storage index (C9)
