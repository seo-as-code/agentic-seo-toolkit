"""GSC performance CSV → SearchPerformance (vertical slice, spec §22).

Reads an already-ingested raw file. Not a GSC extractor: no auth, no API. Expected
columns: date, query, page, country, device, search_type, clicks, impressions, ctr, position
(ctr as a ratio 0-1).
"""

from __future__ import annotations

import csv
from datetime import date
from typing import Any

from agentic_seo.models import (
    Provenance,
    SearchPerformance,
    Source,
    TransformationStep,
    compose_provenance,
    new_id,
    utc_now,
)
from agentic_seo.models.enums import ProducerType
from agentic_seo.storage.filesystem import file_uri_to_path

REQUIRED_COLUMNS = ("date", "query", "page", "clicks", "impressions", "ctr", "position")


class GscCsvNormalizer:
    id = "normalizers.gsc_csv"
    version = "0.1.0"

    def __init__(self, ctr_tolerance: float | None = None) -> None:
        self.ctr_tolerance = ctr_tolerance

    def normalize(self, source: Source) -> list[SearchPerformance]:
        path = file_uri_to_path(source.raw_location)
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise ValueError(f"{path.name}: missing columns {missing}")
            rows = list(reader)

        ids = [new_id("sp") for _ in rows]
        step = TransformationStep(
            step_id=new_id("step"),
            producer_type=ProducerType.NORMALIZER,
            producer_id=self.id,
            producer_version=self.version,
            input_ids=[source.id],
            input_hash=source.raw_hash,
            output_ids=ids,
            parameters={"ctr_tolerance": self.ctr_tolerance} if self.ctr_tolerance is not None else {},
            executed_at=utc_now(),
        )
        provenance: Provenance = compose_provenance([source.provenance], step)
        context = {"ctr_tolerance": self.ctr_tolerance} if self.ctr_tolerance is not None else None

        records: list[SearchPerformance] = []
        for row_number, (row, row_id) in enumerate(zip(rows, ids, strict=True), start=2):
            data: dict[str, Any] = {
                "id": row_id,
                "date": date.fromisoformat(row["date"]),
                "query": row["query"] or None,
                "page": row["page"] or None,
                "country": row.get("country") or None,
                "device": row.get("device") or None,
                "search_type": row.get("search_type") or None,
                "clicks": int(row["clicks"]),
                "impressions": int(row["impressions"]),
                "ctr": float(row["ctr"]),
                "position": float(row["position"]),
                "source_id": source.id,
                "provenance": provenance,
            }
            try:
                records.append(SearchPerformance.model_validate(data, context=context))
            except ValueError as exc:
                raise ValueError(f"{path.name} line {row_number}: {exc}") from exc
        return records
