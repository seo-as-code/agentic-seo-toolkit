"""JSON reporter (vertical slice, spec §22). Renders an ``AuditReportView``."""

from __future__ import annotations

from pathlib import Path

from agentic_seo.reports.assembler import AuditReportView


class JsonReporter:
    format = "json"

    def render(self, view: AuditReportView) -> bytes:
        return view.model_dump_json(indent=2).encode("utf-8")


def write_rendered(content: bytes, *, output_path: Path, project_id: str, report_id: str, suffix: str) -> Path:
    """Write to ``<output_path>/<project_id>/<report_id>.<suffix>`` (spec §19, ADR-022)."""
    target = Path(output_path) / project_id / f"{report_id}.{suffix}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return target
