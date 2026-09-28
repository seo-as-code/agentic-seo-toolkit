"""Custom import-linter contract types (dev tooling, not part of the ``agentic_seo`` package).

``forbidden_external_submodules`` (ADR-024, closes OI-002)
    grimp collapses every import of an external namespace package to its top-level name:
    ``import google.genai`` and ``from google.oauth2 import credentials`` both become an
    import of ``google``. The built-in ``forbidden`` contract therefore cannot forbid
    ``google.genai`` without also forbidding the Google clients that GSC/GA4 collectors
    legitimately need. This contract takes grimp's list of importers of each top-level
    package and re-reads those modules with ``ast`` to resolve the full imported names,
    including ``from google import genai``.

Registered in ``.importlinter`` via ``contract_types``. ``lint-imports`` puts the current
working directory on ``sys.path``, so run it from the repository root.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
from typing import Any

from importlinter import Contract, ContractCheck, fields, output


def imported_names(source: str) -> set[str]:
    """Every absolute module name an import statement in ``source`` may bind.

    ``import a.b.c`` -> {a.b.c}; ``from a.b import c`` -> {a.b, a.b.c}. Relative imports are
    internal and ignored.
    """
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names if alias.name != "*")
    return names


def is_forbidden(name: str, forbidden: list[str]) -> str | None:
    for prefix in forbidden:
        if name == prefix or name.startswith(prefix + "."):
            return prefix
    return None


def _module_file(module: str) -> Path | None:
    root_name = module.split(".")[0]
    spec = importlib.util.find_spec(root_name)
    if spec is None or not spec.submodule_search_locations:
        return None
    base = Path(next(iter(spec.submodule_search_locations)))
    parts = module.split(".")[1:]
    candidate = base.joinpath(*parts)
    if (candidate / "__init__.py").is_file():
        return candidate / "__init__.py"
    as_file = candidate.with_suffix(".py")
    return as_file if as_file.is_file() else None


class ForbiddenExternalSubmodulesContract(Contract):
    """Forbid specific submodules of external packages (e.g. ``google.genai``)."""

    source_modules = fields.ListField(subfield=fields.ModuleField())
    forbidden_modules = fields.ListField(subfield=fields.StringField())

    def check(self, graph: Any, verbose: bool) -> ContractCheck:
        forbidden = [str(m) for m in self.forbidden_modules]  # type: ignore[attr-defined]
        top_levels = {m.split(".")[0] for m in forbidden}
        violations: list[dict[str, Any]] = []

        for source in self.source_modules:  # type: ignore[attr-defined]
            importers = {source.name} | set(graph.find_descendants(source.name))
            for importer in sorted(importers):
                direct = set(graph.find_modules_directly_imported_by(importer))
                if not direct & top_levels:
                    continue
                path = _module_file(importer)
                if path is None:
                    continue
                for name in sorted(imported_names(path.read_text(encoding="utf-8"))):
                    matched = is_forbidden(name, forbidden)
                    if matched:
                        violations.append({"importer": importer, "imported": name, "forbidden": matched})

        return ContractCheck(kept=not violations, metadata={"violations": violations})

    def render_broken_contract(self, check: ContractCheck) -> None:
        for v in check.metadata["violations"]:
            output.print_error(
                f"{v['importer']} is not allowed to import {v['imported']} (forbidden: {v['forbidden']})",
                bold=False,
            )
            output.new_line()
