"""Test 3: configuration works without credentials (spec §17), plus logging basics (spec §18)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from agentic_seo.logging import REDACTED, configure_logging, get_logger
from agentic_seo.rules import params_from_config
from agentic_seo.rules.ctr_opportunity import CtrOpportunityParams, CtrOpportunityRule
from agentic_seo.settings import load_settings

EXAMPLE_YAML = Path(__file__).resolve().parents[1] / "config" / "project.example.yaml"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for key in list(__import__("os").environ):
        if key.startswith("AGENTIC_SEO_"):
            monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)  # no .env in cwd


def test_loads_with_no_yaml_no_env_no_credentials():
    settings = load_settings()
    assert settings.project.id is None
    assert all(not getattr(settings.sources, name).enabled for name in type(settings.sources).model_fields)
    assert settings.ai.provider is None
    assert settings.rules["ctr_opportunity"] == {"min_impressions": 1000, "max_ctr": 0.01}


def test_loads_example_yaml():
    settings = load_settings(EXAMPLE_YAML)
    assert settings.project.id == "example"
    assert settings.project.languages == ["es", "en"]
    assert settings.logging.format == "json"


def test_env_overrides_yaml(monkeypatch):
    monkeypatch.setenv("AGENTIC_SEO_LOGGING__LEVEL", "DEBUG")
    monkeypatch.setenv("AGENTIC_SEO_PROJECT__NAME", "From env")
    settings = load_settings(EXAMPLE_YAML)
    assert settings.logging.level == "DEBUG"
    assert settings.project.name == "From env"
    assert settings.project.id == "example"  # untouched YAML value survives


def test_yaml_overrides_defaults(tmp_path):
    cfg = tmp_path / "p.yaml"
    cfg.write_text("rules:\n  ctr_opportunity:\n    min_impressions: 50\n    max_ctr: 0.2\n", encoding="utf-8")
    assert load_settings(cfg).rules["ctr_opportunity"]["min_impressions"] == 50


def test_unknown_keys_rejected(tmp_path):
    cfg = tmp_path / "p.yaml"
    cfg.write_text("unknown_section: {}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_settings(cfg)


def test_missing_yaml_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_settings(tmp_path / "missing.yaml")


def test_snapshot_hash_is_stable():
    assert load_settings().snapshot_hash() == load_settings().snapshot_hash()


def test_rule_params_come_from_config():
    params = params_from_config(CtrOpportunityRule(), load_settings().rules)
    assert isinstance(params, CtrOpportunityParams)
    assert params.min_impressions == 1000
    with pytest.raises(KeyError):
        params_from_config(CtrOpportunityRule(), {})


def test_json_logging_carries_context_and_redacts_secrets():
    stream = io.StringIO()
    configure_logging(level="DEBUG", fmt="json", stream=stream)
    log = get_logger("tests", run_id="run_1", project_id="prj_1")
    log.info("hello", extra={"event": "test.event", "api_key": "sk-123", "rows": 3})
    record = json.loads(stream.getvalue().strip())
    assert record["run_id"] == "run_1"
    assert record["project_id"] == "prj_1"
    assert record["component"] == "tests"
    assert record["event"] == "test.event"
    assert record["api_key"] == REDACTED
    assert record["rows"] == 3
