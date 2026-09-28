"""Deterministic rules: metrics + thresholds → Findings (spec §3, §16). No LLM here."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agentic_seo.protocols import Rule, RuleParams

RULE_ID_PREFIX = "rules."


def rule_config_key(rule: Rule) -> str:
    """Short rule id used as key under ``settings.rules`` (e.g. ``ctr_opportunity``)."""
    return rule.id.removeprefix(RULE_ID_PREFIX)


def params_from_config(rule: Rule, rules_config: Mapping[str, Mapping[str, Any]]) -> RuleParams:
    """Validate ``rules_config[<short id>]`` with the rule's ``params_model`` (ADR-017)."""
    key = rule_config_key(rule)
    if key not in rules_config:
        raise KeyError(f"no thresholds configured for rule {rule.id!r} (expected rules.{key})")
    return rule.params_model.model_validate(dict(rules_config[key]))
