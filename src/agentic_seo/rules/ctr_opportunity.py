"""Deterministic rule: enough impressions but CTR below threshold (vertical slice, spec §22).

    IF impressions >= min_impressions AND ctr < max_ctr
    THEN Finding(SEARCH.CTR_BELOW_EXPECTED)

Thresholds come from ``settings.rules["ctr_opportunity"]`` via ``CtrOpportunityParams``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar

from pydantic import Field

from agentic_seo.catalog import get_code
from agentic_seo.models import (
    Evidence,
    Finding,
    Metric,
    Run,
    TransformationStep,
    compose_provenance,
    new_id,
    utc_now,
)
from agentic_seo.models.enums import ConfidenceMethod, EvidenceNature, ProducerType
from agentic_seo.protocols import RuleParams, RuleResult


class CtrOpportunityParams(RuleParams):
    min_impressions: int = Field(ge=0)
    max_ctr: float = Field(ge=0.0, le=1.0)


class CtrOpportunityRule:
    id = "rules.ctr_opportunity"
    version = "0.1.0"
    finding_code = "SEARCH.CTR_BELOW_EXPECTED"
    params_model: ClassVar[type[RuleParams]] = CtrOpportunityParams

    def evaluate(self, metrics: Sequence[Metric], params: RuleParams, run: Run) -> RuleResult:
        if not isinstance(params, CtrOpportunityParams):
            raise TypeError(f"{self.id} expects CtrOpportunityParams, got {type(params).__name__}")
        code = get_code(self.finding_code)

        by_dims: dict[tuple[str, str], dict[str, Metric]] = {}
        for metric in metrics:
            if metric.name in ("ctr", "impressions"):
                key = (metric.dimensions.get("page", ""), metric.dimensions.get("query", ""))
                by_dims.setdefault(key, {})[metric.name] = metric

        findings: list[Finding] = []
        evidence: list[Evidence] = []
        for (page, query), pair in sorted(by_dims.items()):
            ctr, impressions = pair.get("ctr"), pair.get("impressions")
            if ctr is None or impressions is None:
                continue
            if not (impressions.value >= params.min_impressions and ctr.value < params.max_ctr):
                continue

            finding_id = new_id("fnd")
            ev_ids = [new_id("evd"), new_id("evd")]
            step = TransformationStep(
                step_id=new_id("step"),
                producer_type=ProducerType.RULE,
                producer_id=self.id,
                producer_version=self.version,
                input_ids=[ctr.id, impressions.id],
                output_ids=[*ev_ids, finding_id],
                parameters=params.model_dump(exclude={"schema_version"}),
                executed_at=utc_now(),
            )
            provenance = compose_provenance([ctr.provenance, impressions.provenance], step, run_id=run.id)
            for ev_id, metric in zip(ev_ids, (ctr, impressions), strict=True):
                evidence.append(
                    Evidence(
                        id=ev_id,
                        nature=EvidenceNature.DERIVED,
                        origin=ProducerType.RULE,
                        source_id=metric.source_id,
                        locator={"page": page, "query": query, "metric": metric.name},
                        observed_value=metric.value,
                        metric_id=metric.id,
                        provenance=provenance,
                    )
                )
            findings.append(
                Finding(
                    id=finding_id,
                    code=code.code,
                    title=code.title,
                    category=code.category,
                    severity=code.default_severity,
                    rule_id=self.id,
                    rule_version=self.version,
                    producer_type=ProducerType.RULE,
                    evidence_ids=ev_ids,
                    affected_urls=[page] if page else [],  # type: ignore[list-item]
                    metric_ids=[ctr.id, impressions.id],
                    confidence=1.0,
                    confidence_method=ConfidenceMethod.DETERMINISTIC,
                    confidence_basis=(
                        "Deterministic threshold check on complete aggregated rows for the period; "
                        "measures the reliability of the observation, not its cause or importance."
                    ),
                    provenance=provenance,
                    run_id=run.id,
                    created_at=step.executed_at,
                    metadata={"query": query},
                )
            )
        return RuleResult(findings=findings, evidence=evidence)
