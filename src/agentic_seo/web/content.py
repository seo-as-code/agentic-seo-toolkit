"""Bounded decoding of HTTP bodies for in-memory inspection (ADR-035).

Stored raw bytes are never altered: these helpers only produce a decoded **copy** for link or
sitemap extraction, capped at ``limit`` bytes so a compressed body cannot expand without bound.
"""

from __future__ import annotations

import zlib
from email.message import Message

GZIP_MAGIC = b"\x1f\x8b"


class ContentDecodingError(ValueError):
    pass


def _inflate(data: bytes, wbits: int, limit: int) -> bytes:
    decompressor = zlib.decompressobj(wbits)
    try:
        out = decompressor.decompress(data, limit)
    except zlib.error as exc:
        raise ContentDecodingError(str(exc)) from exc
    if decompressor.unconsumed_tail:
        raise ContentDecodingError(f"decoded content exceeds {limit} bytes")
    return out


def decode_content_encoding(body: bytes, content_encoding: str | None, limit: int) -> bytes:
    """Undo ``Content-Encoding`` (identity, gzip, deflate) up to ``limit`` decoded bytes."""
    encoding = (content_encoding or "identity").strip().lower()
    if encoding in ("", "identity"):
        return body
    if encoding in ("gzip", "x-gzip"):
        return _inflate(body, 16 + zlib.MAX_WBITS, limit)
    if encoding == "deflate":
        try:
            return _inflate(body, zlib.MAX_WBITS, limit)
        except ContentDecodingError:
            return _inflate(body, -zlib.MAX_WBITS, limit)  # raw deflate, sent by some servers
    raise ContentDecodingError(f"unsupported content-encoding {encoding!r}")


def gunzip_if_gzip(data: bytes, limit: int) -> bytes:
    """Decompress a gzip file (e.g. ``sitemap.xml.gz``) by magic number; otherwise unchanged."""
    return _inflate(data, 16 + zlib.MAX_WBITS, limit) if data.startswith(GZIP_MAGIC) else data


def media_type(content_type: str | None) -> str:
    """``"text/html; charset=utf-8"`` → ``"text/html"``."""
    return (content_type or "").split(";", 1)[0].strip().lower()


def charset(content_type: str | None, default: str = "utf-8") -> str:
    if not content_type:
        return default
    message = Message()
    message["content-type"] = content_type
    value = message.get_param("charset")
    return value.strip().lower() if isinstance(value, str) and value.strip() else default


def decode_text(body: bytes, content_type: str | None) -> str:
    """Text for inspection only; undecodable bytes are replaced, never raised."""
    try:
        return body.decode(charset(content_type), errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")
