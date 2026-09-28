"""Structured logging setup (spec §18). Stdlib ``logging`` only.

Logs are for debugging. Traceability lives in ``Provenance``; never rebuild lineage from logs.

Usage::

    configure_logging(level="INFO", fmt="json")
    log = get_logger("normalizers.gsc_csv", run_id=run.id, project_id=project.id)
    log.info("normalized rows", extra={"event": "normalize.done", "rows": 20})
"""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import MutableMapping
from typing import Any

CONTEXT_FIELDS = ("run_id", "project_id", "component", "event")

REDACTED = "***REDACTED***"
_SENSITIVE_KEY_PARTS = ("password", "passwd", "secret", "token", "api_key", "apikey", "authorization", "credential")

_STANDARD_ATTRS = set(logging.LogRecord("", 0, "", 0, "", None, None).__dict__) | {"message", "asctime"}


def _is_sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(part in lowered for part in _SENSITIVE_KEY_PARTS)


class RedactingFilter(logging.Filter):
    """Replaces values of known-sensitive ``extra`` keys with a placeholder."""

    def filter(self, record: logging.LogRecord) -> bool:
        for key in list(record.__dict__):
            if key not in _STANDARD_ATTRS and _is_sensitive(key):
                record.__dict__[key] = REDACTED
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


class TextFormatter(logging.Formatter):
    def __init__(self) -> None:
        super().__init__("%(asctime)s %(levelname)s %(name)s [%(component)s run=%(run_id)s] %(message)s")

    def format(self, record: logging.LogRecord) -> str:
        for key in CONTEXT_FIELDS:
            if not hasattr(record, key):
                setattr(record, key, "-")
        return super().format(record)


ROOT_LOGGER = "agentic_seo"


def configure_logging(level: str = "INFO", fmt: str = "json", stream: Any = None) -> logging.Logger:
    """Configure the ``agentic_seo`` logger tree. Idempotent."""
    logger = logging.getLogger(ROOT_LOGGER)
    logger.setLevel(level)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setFormatter(JsonFormatter() if fmt == "json" else TextFormatter())
    handler.addFilter(RedactingFilter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger


class ContextAdapter(logging.LoggerAdapter[logging.Logger]):
    """Injects run_id / project_id / component into every record."""

    def process(self, msg: Any, kwargs: MutableMapping[str, Any]) -> tuple[Any, MutableMapping[str, Any]]:
        extra = dict(self.extra or {})
        extra.update(kwargs.get("extra") or {})
        kwargs["extra"] = extra
        return msg, kwargs


def get_logger(component: str, *, run_id: str | None = None, project_id: str | None = None) -> ContextAdapter:
    logger = logging.getLogger(f"{ROOT_LOGGER}.{component}")
    return ContextAdapter(logger, {"component": component, "run_id": run_id, "project_id": project_id})
