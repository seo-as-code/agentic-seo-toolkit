"""Diagnosis: explanatory interpretation of one or more findings (spec §11).

``confidence`` measures the strength of support from the available evidence, not the
probability that the cause is true (spec §6.1). Validators that need to resolve IDs
(experiment status, evidence nature) run in the ReportAssembler (ADR-020).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from agentic_seo.models.base import Confidence, EntityModel, check_confidence_method
from agentic_seo.models.enums import CausalClaimLevel, ConfidenceMethod, EvidencePolarity, ProducerType
from agentic_seo.models.provenance import EvidenceLink


class Diagnosis(EntityModel):
    statement: str = Field(min_length=1)
    supporting_finding_ids: list[str] = Field(min_length=1)
    evidence: list[EvidenceLink] = Field(default_factory=list)
    causal_hypothesis: str | None = None
    causal_claim_level: CausalClaimLevel
    alternative_hypotheses: list[str] = Field(default_factory=list)
    experiment_ids: list[str] = Field(default_factory=list)
    impact: str = Field(min_length=1)
    affected_metric_ids: list[str] = Field(default_factory=list)
    confidence: Confidence
    confidence_method: ConfidenceMethod
    confidence_basis: str = Field(min_length=1)
    producer_type: ProducerType
    llm_call_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self) -> Diagnosis:
        check_confidence_method(self.confidence_method.value, deterministic_allowed=False)
        if self.producer_type is ProducerType.LLM and not self.llm_call_id:
            raise ValueError("llm_call_id is required when producer_type is 'llm'")
        confirmed = self.causal_claim_level is CausalClaimLevel.CONFIRMED_CAUSE
        if confirmed:
            if not self.experiment_ids:
                raise ValueError("confirmed_cause requires at least one experiment_id")
            if not any(link.polarity is EvidencePolarity.SUPPORTS for link in self.evidence):
                raise ValueError("confirmed_cause requires at least one 'supports' EvidenceLink")
        if self.confidence == 1.0 and not confirmed:
            raise ValueError("Diagnosis.confidence == 1.0 is only allowed with causal_claim_level 'confirmed_cause'")
        has_contradiction = any(link.polarity is EvidencePolarity.CONTRADICTS for link in self.evidence)
        if has_contradiction and not self.alternative_hypotheses:
            raise ValueError("contradicting evidence requires at least one alternative hypothesis")
        return self
