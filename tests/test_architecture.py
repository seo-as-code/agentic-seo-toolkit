"""Tests 4, 5, 8b, 8e, 10: imports, layer contracts, reference policy, schemas (spec §21)."""

from __future__ import annotations

import importlib
import os
import pkgutil
import shutil
import subprocess
import sys
import types
import typing
from pathlib import Path

import pytest
from pydantic import BaseModel

import agentic_seo
from agentic_seo.models import (
    ENTITY_MODELS,
    PUBLIC_MODELS,
    STATE_MODELS,
    VALUE_OBJECT_MODELS,
    AgenticBaseModel,
    EntityModel,
    ValueObject,
)
from agentic_seo.protocols import RuleParams

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))

ALL_MODULES = sorted(m.name for m in pkgutil.walk_packages(agentic_seo.__path__, prefix="agentic_seo."))


# -- Test 4: every module imports -----------------------------------------------------


@pytest.mark.parametrize("module_name", ALL_MODULES)
def test_module_imports(module_name):
    importlib.import_module(module_name)


def test_expected_layers_exist():
    expected = {
        "models",
        "catalog",
        "sources",
        "collectors",
        "normalizers",
        "analyzers",
        "rules",
        "interpreters",
        "agents",
        "workflows",
        "storage",
        "reports",
        "web",
    }
    subpackages = {m.name for m in pkgutil.iter_modules(agentic_seo.__path__) if m.ispkg}
    assert expected <= subpackages


def test_agents_and_workflows_are_empty_in_phase_0():
    # collectors stopped being empty in Phase 1B.2 (ADR-035); see test_native_crawler.py
    for pkg in ("agentic_seo.agents", "agentic_seo.workflows", "agentic_seo.interpreters"):
        module = importlib.import_module(pkg)
        assert list(pkgutil.iter_modules(module.__path__)) == [], f"{pkg} must stay empty in Phase 0"


# -- Test 5: import-linter contracts --------------------------------------------------


def test_import_linter_contracts_hold(monkeypatch):
    from importlinter.cli import lint_imports

    monkeypatch.chdir(ROOT)
    assert lint_imports(config_filename=str(ROOT / ".importlinter")) == 0


# -- Test 8e: base hierarchy matches the spec classification --------------------------

SPEC_ENTITIES = {
    "Project",
    "Run",
    "Source",
    "Collection",
    "RawArtifact",
    "NormalizationOutcome",
    "Evidence",
    "Metric",
    "CrawlResource",
    "HtmlDocument",
    "SearchPerformance",
    "AnalyticsData",
    "Entity",
    "AIVisibilityObservation",
    "Finding",
    "Diagnosis",
    "Recommendation",
    "LLMCall",
    "Experiment",
    "AuditReport",
}
SPEC_VALUE_OBJECTS = {
    "Period",
    "CollectionAttempt",
    "CoverageReport",
    "FailedUnit",
    "SkippedUnit",
    "ImportCatalogRef",
    "ImportEvidence",
    "ImportMetadataEntry",
    "ImportMetadataGroup",
    "ImportMetadataEnvelope",
    "FieldUnavailability",
    "UrlReference",
    "RobotsDirectives",
    "LinkHeaderEntry",
    "HttpResponseFacts",
    "Heading",
    "HreflangAlternate",
    "Link",
    "Provenance",
    "TransformationStep",
    "ValidationPlan",
    "Outcome",
    "Citation",
    "EntityMention",
    "EntityRelationship",
    "EvidenceLink",
    "ArmSpec",
    "ExperimentResult",
    "StepRecord",
    "PendingAction",
    "ErrorRecord",
    "ToolSpec",
    "ToolResult",
    "RuleParams",
}


def test_classification_matches_spec():
    assert {m.__name__ for m in ENTITY_MODELS} == SPEC_ENTITIES
    assert {m.__name__ for m in VALUE_OBJECT_MODELS} | {RuleParams.__name__} == SPEC_VALUE_OBJECTS
    assert all(issubclass(m, EntityModel) for m in ENTITY_MODELS)
    assert all(issubclass(m, ValueObject) and not issubclass(m, EntityModel) for m in VALUE_OBJECT_MODELS)
    assert issubclass(RuleParams, ValueObject)


@pytest.mark.parametrize("model", [*VALUE_OBJECT_MODELS, RuleParams], ids=lambda m: m.__name__)
def test_value_objects_have_no_identity(model):
    assert "id" not in model.model_fields
    assert "revision" not in model.model_fields


def test_every_model_is_strict_and_versioned():
    for model in PUBLIC_MODELS:
        assert issubclass(model, AgenticBaseModel)
        assert model.model_config.get("extra") == "forbid"
        assert "schema_version" in model.model_fields
    for model in (*ENTITY_MODELS, *VALUE_OBJECT_MODELS):
        assert model.model_config.get("frozen") is True
    for model in STATE_MODELS:
        assert model.model_config.get("frozen") is False


# -- Test 8b: no entity nests another entity ------------------------------------------


def _model_types(annotation: object) -> set[type[BaseModel]]:
    found: set[type[BaseModel]] = set()
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        found.add(annotation)
        for field in annotation.model_fields.values():
            found |= _model_types(field.annotation)
        return found
    origin = typing.get_origin(annotation)
    if origin is typing.Annotated:
        return _model_types(typing.get_args(annotation)[0])
    if origin is not None or isinstance(annotation, types.UnionType):
        for arg in typing.get_args(annotation):
            found |= _model_types(arg)
    return found


@pytest.mark.parametrize("model", [*ENTITY_MODELS, *VALUE_OBJECT_MODELS], ids=lambda m: m.__name__)
def test_no_entity_is_nested(model):
    nested: set[type[BaseModel]] = set()
    for field in model.model_fields.values():
        nested |= _model_types(field.annotation)
    offenders = sorted(t.__name__ for t in nested if issubclass(t, EntityModel))
    assert offenders == [], f"{model.__name__} embeds entities {offenders}; reference them by id"


# -- Test 10: JSON Schema export ------------------------------------------------------


def test_json_schema_export(tmp_path):
    from export_schemas import export_schemas

    written = export_schemas(tmp_path)
    assert len(written) == len(PUBLIC_MODELS) + 1
    for path in written:
        assert path.read_text(encoding="utf-8").startswith("{")


# -- OI-002 / ADR-024: Google SDK restrictions ----------------------------------------

GENAI = ["google.genai", "google.generativeai", "google.ai.generativelanguage", "google.cloud.aiplatform", "vertexai"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import google.genai", {"google.genai"}),
        ("from google import genai", {"google", "google.genai"}),
        ("from google import (\n    genai,\n)", {"google", "google.genai"}),
        ("from google.genai import types", {"google.genai", "google.genai.types"}),
        ("import vertexai", {"vertexai"}),
        ("from .sibling import x", set()),
    ],
)
def test_imported_names_resolves_namespace_submodules(source, expected):
    from import_contracts import imported_names

    assert imported_names(source) == expected


@pytest.mark.parametrize(
    ("name", "forbidden"),
    [
        ("google.genai", True),
        ("google.genai.types", True),
        ("google.generativeai", True),
        ("vertexai.preview", True),
        ("google.oauth2", False),
        ("google.oauth2.credentials", False),
        ("google.analytics.data_v1beta", False),
        ("googleapiclient.discovery", False),
        ("google", False),
    ],
)
def test_genai_prefixes_do_not_catch_gsc_ga4_clients(name, forbidden):
    from import_contracts import is_forbidden

    assert (is_forbidden(name, GENAI) is not None) is forbidden


def _lint_copy_with_probe(tmp_path: Path, layer: str, probe_source: str) -> subprocess.CompletedProcess[str]:
    """Run lint-imports on a throwaway copy of the package with one extra probe module."""
    work = tmp_path / "work"
    shutil.copytree(ROOT / "src" / "agentic_seo", work / "agentic_seo", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "tools", work / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / ".importlinter", work / ".importlinter")
    (work / "agentic_seo" / layer / "_probe.py").write_text(probe_source, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(work), "PYTHONIOENCODING": "utf-8"}
    code = "import sys; from importlinter.cli import lint_imports; sys.exit(lint_imports(no_cache=True, no_logo=True))"
    return subprocess.run(
        [sys.executable, "-c", code], cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", check=False
    )


LEGIT_GOOGLE_CLIENTS = (
    "from google.oauth2 import credentials\n"
    "from google.analytics.data_v1beta import BetaAnalyticsDataClient\n"
    "from googleapiclient.discovery import build\n"
    "from google_auth_oauthlib.flow import InstalledAppFlow\n"
)


def test_collectors_may_use_gsc_ga4_google_clients(tmp_path):
    result = _lint_copy_with_probe(tmp_path, "collectors", LEGIT_GOOGLE_CLIENTS)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("layer", "probe", "expected"),
    [
        ("collectors", "from google import genai\n", "collectors._probe is not allowed to import google.genai"),
        ("collectors", "import google.generativeai as gg\n", "is not allowed to import google.generativeai"),
        ("rules", "from google import (\n    genai,\n)\n", "rules._probe is not allowed to import google.genai"),
        ("analyzers", "import vertexai\n", "vertexai"),
        ("normalizers", "from google.oauth2 import credentials\n", "import no Google SDK BROKEN"),
    ],
)
def test_google_genai_and_misplaced_google_sdks_break_contracts(tmp_path, layer, probe, expected):
    result = _lint_copy_with_probe(tmp_path, layer, probe)
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert expected in output, output
