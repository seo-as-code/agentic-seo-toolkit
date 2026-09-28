"""Finding: a technical observation. Not a diagnosis (spec §10).

``confidence`` measures how reliable the *observation* is (spec §6.1).
"""

from __future__ import annotations

from typing import Any

from pydantic import AnyHttpUrl, Field, model_validator

from agentic_seo.models.base import Confidence, EntityModel, UtcDatetime, check_confidence_method
from agentic_seo.models.enums import ConfidenceMethod, FindingCategory, ProducerType, Severity
from agentic_seo.models.provenance import Provenance


class Finding(EntityModel):
    code: str = Field(min_length=1)
    title: str = Field(min_length=1)
    category: FindingCategory
    severity: Severity
    rule_id: str | None = None
    rule_version: str | None = None
    producer_type: ProducerType
    evidence_ids: list[str] = Field(min_length=1)
    affected_entity_ids: list[str] = Field(default_factory=list)
    affected_urls: list[AnyHttpUrl] = Field(default_factory=list)
    metric_ids: list[str] = Field(default_factory=list)
    confidence: Confidence
    confidence_method: ConfidenceMethod
    confidence_basis: str = Field(min_length=1)
    provenance: Provenance
    run_id: str = Field(min_length=1)
    created_at: UtcDatetime
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self) -> Finding:
        is_rule = self.producer_type is ProducerType.RULE
        if is_rule and not (self.rule_id and self.rule_version):
            raise ValueError("rule_id and rule_version are required when producer_type is 'rule'")
        check_confidence_method(self.confidence_method.value, deterministic_allowed=is_rule)
        if self.provenance.run_id != self.run_id:
            raise ValueError("Finding.provenance.run_id must equal Finding.run_id")
        return self
