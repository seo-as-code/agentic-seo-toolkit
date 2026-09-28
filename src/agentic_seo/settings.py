"""Centralised configuration (spec §17).

Precedence (lowest → highest): defaults in code < project YAML < environment variables
(``AGENTIC_SEO_*``, nested with ``__``, also read from ``.env``). Works with no YAML, no
``.env`` and no credentials: every source is disabled by default.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectSettings(_Section):
    id: str | None = None
    name: str | None = None
    domain: str | None = None
    countries: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    sector: str | None = None
    confidentiality: Literal["public", "client_confidential", "anonymized"] = "client_confidential"


class SourceToggle(BaseModel):
    """A data source switch. Extra keys (property, export_path…) are source-specific."""

    model_config = ConfigDict(extra="allow")

    enabled: bool = False


class SourcesSettings(_Section):
    gsc: SourceToggle = Field(default_factory=SourceToggle)
    ga4: SourceToggle = Field(default_factory=SourceToggle)
    crux: SourceToggle = Field(default_factory=SourceToggle)
    screaming_frog: SourceToggle = Field(default_factory=SourceToggle)
    dataforseo: SourceToggle = Field(default_factory=SourceToggle)


class AISettings(_Section):
    provider: str | None = None
    model: str | None = None


class StorageSettings(_Section):
    path: Path = Path("./data")


class ReportingSettings(_Section):
    output_path: Path = Path("./output")
    languages: list[str] = Field(default_factory=lambda: ["es", "en"])


class LoggingSettings(_Section):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    format: Literal["json", "text"] = "json"


def _default_rules() -> dict[str, dict[str, Any]]:
    return {"ctr_opportunity": {"min_impressions": 1000, "max_ctr": 0.01}}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AGENTIC_SEO_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    project: ProjectSettings = Field(default_factory=ProjectSettings)
    sources: SourcesSettings = Field(default_factory=SourcesSettings)
    rules: dict[str, dict[str, Any]] = Field(default_factory=_default_rules)
    ai: AISettings = Field(default_factory=AISettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    reporting: ReportingSettings = Field(default_factory=ReportingSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    yaml_file: ClassVar[Path | None] = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        sources: list[PydanticBaseSettingsSource] = [init_settings, env_settings, dotenv_settings]
        if cls.yaml_file is not None:
            sources.append(YamlConfigSettingsSource(settings_cls, yaml_file=cls.yaml_file))
        return tuple(sources)

    def snapshot_hash(self) -> str:
        """sha256 of the effective configuration, for ``Run.config_snapshot_hash``."""
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_settings(config_file: str | Path | None = None, *, env_file: str | Path | None = ".env") -> Settings:
    """Load settings from an optional project YAML, then env vars on top.

    ``config_file=None`` → defaults + env only. A missing ``.env`` is ignored.
    """
    yaml_path = Path(config_file) if config_file is not None else None
    if yaml_path is not None and not yaml_path.is_file():
        raise FileNotFoundError(f"config file not found: {yaml_path}")

    settings_cls: type[Settings] = Settings
    if yaml_path is not None:
        settings_cls = type("FileSettings", (Settings,), {"yaml_file": yaml_path})
    return settings_cls(_env_file=env_file)
