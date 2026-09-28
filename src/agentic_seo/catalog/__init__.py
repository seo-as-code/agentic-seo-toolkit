"""Finding-code catalogue loader (spec §6, §33.6).

Codes are validated here, by the rules that emit them, not inside the ``Finding`` model.
"""

from __future__ import annotations

from functools import lru_cache
from importlib import resources

import yaml
from pydantic import BaseModel, ConfigDict

from agentic_seo.models.enums import FindingCategory, Severity


class FindingCode(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    title: str
    description: str
    category: FindingCategory
    default_severity: Severity
    implemented: bool


class UnknownFindingCode(KeyError):
    pass


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, FindingCode]:
    raw = yaml.safe_load(resources.files(__package__).joinpath("finding_codes.yaml").read_text(encoding="utf-8"))
    return {code: FindingCode(code=code, **spec) for code, spec in raw["codes"].items()}


def get_code(code: str) -> FindingCode:
    catalog = load_catalog()
    if code not in catalog:
        raise UnknownFindingCode(f"finding code {code!r} is not in catalog/finding_codes.yaml")
    return catalog[code]
