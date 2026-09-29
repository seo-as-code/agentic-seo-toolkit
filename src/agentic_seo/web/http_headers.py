"""Deterministic parsing of SEO-relevant HTTP response headers (ADR-036, 1B.3a).

- ``parse_link_header``: RFC 8288 ``Link`` values → ``(target, rels, hreflang)``.
- ``parse_x_robots_tag``: one ``X-Robots-Tag`` value → ``(bot, directives)``. A leading
  ``<token>:`` names a user agent unless the token is itself a directive that takes a value
  (``unavailable_after``, ``max-snippet``…). Directives are lower-cased and trimmed, never
  interpreted.
- ``parse_content_type`` / ``parse_http_date``: media type + charset; RFC 9110 date → UTC.
"""

from __future__ import annotations

from datetime import UTC, datetime
from email.message import Message
from email.utils import parsedate_to_datetime

_VALUED_DIRECTIVES = frozenset(
    {"unavailable_after", "max-snippet", "max-image-preview", "max-video-preview", "indexifembedded"}
)


def _split_outside(value: str, separator: str) -> list[str]:
    """Split on ``separator`` outside ``<…>`` and double quotes."""
    parts: list[str] = []
    current: list[str] = []
    in_angle = in_quote = False
    for char in value:
        if char == '"' and not in_angle:
            in_quote = not in_quote
        elif char == "<" and not in_quote:
            in_angle = True
        elif char == ">" and not in_quote:
            in_angle = False
        if char == separator and not in_angle and not in_quote:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    return parts


def parse_link_header(value: str) -> list[tuple[str, list[str], str | None]]:
    entries: list[tuple[str, list[str], str | None]] = []
    for item in _split_outside(value, ","):
        item = item.strip()
        if not item.startswith("<") or ">" not in item:
            continue
        target, _, params = item[1:].partition(">")
        rels: list[str] = []
        hreflang: str | None = None
        for param in _split_outside(params, ";"):
            key, sep, raw = param.strip().partition("=")
            if not sep:
                continue
            key = key.strip().lower()
            val = raw.strip().strip('"')
            if key == "rel":
                rels = val.lower().split()
            elif key == "hreflang" and val:
                hreflang = val
        entries.append((target.strip(), rels, hreflang))
    return entries


def parse_x_robots_tag(value: str) -> tuple[str | None, list[str]]:
    text = value.strip()
    bot: str | None = None
    head, sep, rest = text.partition(":")
    if sep and head.strip() and " " not in head.strip() and "," not in head:
        candidate = head.strip().lower()
        if candidate not in _VALUED_DIRECTIVES:
            bot, text = candidate, rest
    directives = [" ".join(part.split()).lower() for part in text.split(",")]
    return bot, [d for d in directives if d]


def parse_content_type(value: str | None) -> tuple[str | None, str | None]:
    if value is None or not value.strip():
        return None, None
    message = Message()
    message["content-type"] = value
    media = value.split(";", 1)[0].strip().lower() or None
    charset = message.get_param("charset")
    return media, charset.strip().lower() if isinstance(charset, str) and charset.strip() else None


def parse_http_date(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = parsedate_to_datetime(value.strip())
    except (TypeError, ValueError, IndexError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)
