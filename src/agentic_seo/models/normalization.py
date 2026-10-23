"""NormalizationOutcome: the record of one completed normalization of a Collection (ADR-039, ADR-041).

SPEC-PIPE-001 C7. One immutable record (revision 1 only) per (``collection_id``,
``normalizer_id``, ``normalizer_version``), with a deterministic id. It is written **last**, after
every object of that normalization: objects without a record are an incomplete normalization and
must not be consumed (ADR-039 I-H). An exception is still an exception: no record means "no
completed normalization".

- ``normalized``: counts per normalized model (zero is valid), discards per ``DiscardReason``,
  fields left ``mapping_unverified``; no reason codes.
- ``rejected``: framing failure only (the units cannot be established); no objects, no discards,
  no unverified fields, at least one reason code (ADR-039 I-B).

The model holds counts and digests, never the object ids (a crawl can emit thousands): the
storage keeps the index and verifies it against ``objects_digest`` (C9). ``details`` holds only
names, fingerprints and codes, never data values (``DATA_GOVERNANCE.md``).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from typing import Self

from pydantic import Field, JsonValue, NonNegativeInt, model_validator

from agentic_seo.models.base import EntityModel, Sha256, deterministic_id
from agentic_seo.models.enums import DiscardReason, NormalizationOutcomeKind, ProducerType
from agentic_seo.models.provenance import Provenance


def normalization_outcome_id_for(collection_id: str, normalizer_id: str, normalizer_version: str) -> str:
    """Deterministic id of the record (ADR-039): the normalizer version implies its catalog versions."""
    return deterministic_id("nout", collection_id, normalizer_id, normalizer_version)


def digest_of_sorted(values: Iterable[str]) -> str:
    """sha256 of the canonical JSON array of ``values`` sorted (``objects_digest``, ``inputs_digest``)."""
    canonical = json.dumps(sorted(values), separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


EMPTY_DIGEST = digest_of_sorted([])
"""``objects_digest`` of a normalization that emitted no object."""


class NormalizationOutcome(EntityModel):
    collection_id: str = Field(min_length=1)
    normalizer_id: str = Field(min_length=1)
    normalizer_version: str = Field(min_length=1)
    outcome: NormalizationOutcomeKind
    object_counts: dict[str, NonNegativeInt] = Field(default_factory=dict)  # normalized model -> count
    discarded_units: dict[DiscardReason, NonNegativeInt] = Field(default_factory=dict)
    unverified_fields: dict[str, list[str]] = Field(default_factory=dict)  # model -> canonical field names
    objects_digest: Sha256  # digest_of_sorted(ids of every emitted object)
    inputs_digest: Sha256  # digest_of_sorted(raw_hash of every covered raw, discarded units included)
    reason_codes: list[str] = Field(default_factory=list)  # closed set per catalog and version
    details: dict[str, JsonValue] = Field(default_factory=dict)  # names, fingerprints and codes only
    provenance: Provenance

    @model_validator(mode="after")
    def _check_record(self) -> Self:
        expected = normalization_outcome_id_for(self.collection_id, self.normalizer_id, self.normalizer_version)
        if self.id != expected:
            raise ValueError("id must be normalization_outcome_id_for(collection, normalizer, version)")
        if self.revision != 1:
            raise ValueError("a NormalizationOutcome is immutable: revision 1 only")
        if any(not name for name in self.object_counts):
            raise ValueError("object_counts keys must be non-empty model names")
        for model, fields in self.unverified_fields.items():
            if not model or not fields or any(not f for f in fields) or len(set(fields)) != len(fields):
                raise ValueError("unverified_fields maps a model name to a non-empty list of unique field names")
        if any(not code for code in self.reason_codes) or len(set(self.reason_codes)) != len(self.reason_codes):
            raise ValueError("reason_codes must be unique and non-empty")

        emitted = sum(self.object_counts.values())
        if self.outcome is NormalizationOutcomeKind.REJECTED:
            if self.object_counts or self.discarded_units or self.unverified_fields:
                raise ValueError("a rejected normalization has no objects, discards or unverified fields")
            if not self.reason_codes:
                raise ValueError("a rejected normalization requires at least one reason code")
        elif self.reason_codes:
            raise ValueError("reason_codes are only allowed when the outcome is 'rejected'")
        if (emitted == 0) != (self.objects_digest == EMPTY_DIGEST):
            raise ValueError("objects_digest must be the empty digest if and only if no object was emitted")

        prov = self.provenance
        if prov.run_id is not None:
            raise ValueError("a NormalizationOutcome is acquisition data: provenance.run_id must be None")
        if prov.collection_ids != [self.collection_id]:
            raise ValueError("provenance must cite exactly its collection")
        if len(prov.steps) != 1:
            raise ValueError("provenance records exactly one normalization step")
        step = prov.steps[0]
        if (step.producer_type, step.producer_id, step.producer_version) != (
            ProducerType.NORMALIZER,
            self.normalizer_id,
            self.normalizer_version,
        ):
            raise ValueError("the provenance step must be produced by this normalizer and version")
        return self


__all__ = ["EMPTY_DIGEST", "NormalizationOutcome", "digest_of_sorted", "normalization_outcome_id_for"]
