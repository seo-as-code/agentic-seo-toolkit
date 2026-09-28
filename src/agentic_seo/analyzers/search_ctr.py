"""SearchPerformance → CTR and impressions metrics per page/query (vertical slice, spec §22).

Computes metrics only; it does not judge them (that is the rules layer).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from agentic_seo.models import (
    AgenticBaseModel,
    Metric,
    Run,
    SearchPerformance,
    TransformationStep,
    compose_provenance,
    new_id,
    utc_now,
)
from agentic_seo.models.enums import ProducerType


class SearchCtrAnalyzer:
    id = "analyzers.search_ctr"
    version = "0.1.0"

    def analyze(self, data: Sequence[AgenticBaseModel], run: Run) -> list[Metric]:
        rows: list[SearchPerformance] = []
        for item in data:
            if not isinstance(item, SearchPerformance):
                raise TypeError(f"{self.id} only accepts SearchPerformance, got {type(item).__name__}")
            rows.append(item)
        if not rows:
            return []

        groups: dict[tuple[str, str, str], list[SearchPerformance]] = defaultdict(list)
        for row in rows:
            groups[(row.source_id, str(row.page or ""), row.query or "")].append(row)

        planned: list[tuple[str, str, float, str, dict[str, str], list[SearchPerformance]]] = []
        for (_source_id, page, query), members in sorted(groups.items()):
            clicks = sum(r.clicks for r in members)
            impressions = sum(r.impressions for r in members)
            ctr = clicks / impressions if impressions else 0.0
            dims = {"page": page, "query": query}
            planned.append((new_id("met"), "impressions", float(impressions), "count", dims, members))
            planned.append((new_id("met"), "ctr", ctr, "ratio", dims, members))

        step = TransformationStep(
            step_id=new_id("step"),
            producer_type=ProducerType.ANALYZER,
            producer_id=self.id,
            producer_version=self.version,
            input_ids=[r.id for r in rows],
            output_ids=[p[0] for p in planned],
            parameters={"group_by": ["page", "query"]},
            executed_at=utc_now(),
        )

        metrics: list[Metric] = []
        for metric_id, name, value, unit, dims, members in planned:
            metrics.append(
                Metric(
                    id=metric_id,
                    name=name,
                    value=value,
                    unit=unit,
                    period=run.period,
                    dimensions=dims,
                    source_id=members[0].source_id,
                    provenance=compose_provenance([m.provenance for m in members], step, run_id=run.id),
                )
            )
        return metrics
