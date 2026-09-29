"""Layer interfaces (spec §16, ADR-017).

Implementations conform structurally; they do not need to inherit from these protocols.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, ClassVar, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, model_validator

from agentic_seo.models import (
    AgenticBaseModel,
    Collection,
    Diagnosis,
    EntityModel,
    Evidence,
    Finding,
    Metric,
    Project,
    RawArtifact,
    Run,
    ValueObject,
)
from agentic_seo.models.enums import SourceType

if TYPE_CHECKING:  # spec §33.1: avoids a runtime protocols <-> reports cycle
    from agentic_seo.reports.assembler import AuditReportView

T = TypeVar("T", bound=AgenticBaseModel)
E = TypeVar("E", bound=EntityModel)


class RuleParams(ValueObject):
    """Base class for a rule's thresholds. Each rule defines its own subclass (ADR-017)."""


class RuleResult(BaseModel):
    """Transient output of ``Rule.evaluate``. Not persisted (spec §5, §16)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    findings: list[Finding]
    evidence: list[Evidence]

    @model_validator(mode="after")
    def _check_evidence_closure(self) -> RuleResult:
        available = {e.id for e in self.evidence}
        for finding in self.findings:
            missing = [eid for eid in finding.evidence_ids if eid not in available]
            if missing:
                raise ValueError(f"finding {finding.id} cites evidence not in RuleResult.evidence: {missing}")
        return self


class Collector(Protocol):
    """Performs one acquisition (Collection) and stores its raw artifacts (ADR-025, ADR-033)."""

    source_type: SourceType

    def collect(self, project: Project, collection: Collection) -> list[RawArtifact]: ...


class Normalizer(Protocol[T]):
    def normalize(self, artifact: RawArtifact) -> list[T]: ...


class Analyzer(Protocol):
    id: str
    version: str

    def analyze(self, data: Sequence[AgenticBaseModel], run: Run) -> list[Metric]: ...


class Rule(Protocol):
    id: str
    version: str
    finding_code: str
    params_model: ClassVar[type[RuleParams]]

    def evaluate(self, metrics: Sequence[Metric], params: RuleParams, run: Run) -> RuleResult: ...


class Interpreter(Protocol):
    """Future LLM layer (Phase 5). Must record an LLMCall for every diagnosis it drafts."""

    def interpret(self, findings: Sequence[Finding], evidence: Sequence[Evidence]) -> list[Diagnosis]: ...


class Repository(Protocol):
    """Append-only entity store with revisions (spec §5.1, ADR-019)."""

    def put(self, obj: EntityModel) -> str: ...

    def put_idempotent(self, obj: EntityModel) -> str:
        """Idempotent write for deterministic producers (ADR-037): identical → no-op; different → error."""
        ...

    def get(self, model: type[E], id: str, revision: int | None = None) -> E: ...

    def get_many(self, model: type[E], ids: Sequence[str]) -> list[E]: ...


class Reporter(Protocol):
    format: str

    def render(self, view: AuditReportView) -> bytes: ...
