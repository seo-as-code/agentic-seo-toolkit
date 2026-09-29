"""URL normalisation and scope (ADR-035).

``normalize_url`` produces the key used to deduplicate a crawl frontier. Rules (RFC 3986 §6.2.2
syntax-based normalisation, plus crawl conventions):

- resolve against ``base``; only ``http`` / ``https``; URLs with user info are rejected;
- scheme and host lower-cased; host IDNA-encoded; trailing dot of the host removed;
- default port removed (80 for http, 443 for https);
- dot segments removed; empty path → ``/``;
- percent-encoding: hex digits upper-cased, escapes of unreserved characters decoded,
  characters that are not allowed in a URI (spaces, non-ASCII…) percent-encoded as UTF-8;
- fragment dropped; query kept byte-for-byte in its original order (no sorting, no removal of
  parameters); an empty query (``?`` with nothing after it) is dropped;
- no other rewriting: trailing slashes, ``index.html``, ``www.`` and case of the path are kept.
"""

from __future__ import annotations

import re
from urllib.parse import SplitResult, urljoin, urlsplit, urlunsplit

_DEFAULT_PORTS = {"http": 80, "https": 443}
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
_ALLOWED = _UNRESERVED | frozenset(":/?#[]@!$&'()*+,;=%")
_ESCAPE_RE = re.compile(r"%([0-9A-Fa-f]{2})")


def normalize_percent_encoding(text: str) -> str:
    """Upper-case escapes, decode escaped unreserved characters, encode disallowed characters."""

    def fix_escape(match: re.Match[str]) -> str:
        char = chr(int(match.group(1), 16))
        return char if char in _UNRESERVED else f"%{match.group(1).upper()}"

    decoded = _ESCAPE_RE.sub(fix_escape, text)
    out: list[str] = []
    i = 0
    while i < len(decoded):
        char = decoded[i]
        if char == "%" and _ESCAPE_RE.match(decoded, i):
            out.append(decoded[i : i + 3])
            i += 3
            continue
        if char in _ALLOWED and char != "%":
            out.append(char)
        else:
            out.extend(f"%{byte:02X}" for byte in char.encode("utf-8"))
        i += 1
    return "".join(out)


def remove_dot_segments(path: str) -> str:
    """RFC 3986 §5.2.4."""
    output: list[str] = []
    for segment in path.split("/"):
        if segment == "..":
            if len(output) > 1:
                output.pop()
        elif segment != ".":
            output.append(segment)
    result = "/".join(output)
    if path.endswith(("/.", "/..")):
        result += "/"
    if path.startswith("/") and not result.startswith("/"):
        result = "/" + result
    return result


def _host(parts: SplitResult) -> str | None:
    host = parts.hostname
    if not host:
        return None
    host = host.rstrip(".").lower()
    if not host:
        return None
    if ":" in host:  # IPv6 literal
        return f"[{host}]"
    try:
        return host.encode("idna").decode("ascii")
    except UnicodeError:
        return None


def normalize_url(url: str, base: str | None = None) -> str | None:
    """Normalized URL (the technical join and deduplication key), or ``None`` if not crawlable.

    Not a *canonical URL*: in this project "canonical" means only the ``rel=canonical`` SEO signal
    (ADR-036, I-2).
    """
    raw = url.strip()
    if not raw:
        return None
    try:
        absolute = urljoin(base, raw) if base else raw
        parts = urlsplit(absolute)
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in _DEFAULT_PORTS or parts.username is not None or parts.password is not None:
        return None
    host = _host(parts)
    if host is None:
        return None
    netloc = host if port is None or port == _DEFAULT_PORTS[scheme] else f"{host}:{port}"
    path = remove_dot_segments(normalize_percent_encoding(parts.path or "/")) or "/"
    query = normalize_percent_encoding(parts.query)
    return urlunsplit((scheme, netloc, path, query, ""))


def host_of(url: str) -> str:
    """Host of an already normalised URL (without port)."""
    return urlsplit(url).hostname or ""


def origin_of(url: str) -> str:
    """``scheme://host[:port]`` of an already normalised URL (the robots.txt scope, RFC 9309)."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def path_and_query(url: str) -> str:
    """Path plus ``?query`` of an already normalised URL (what robots rules match against)."""
    parts = urlsplit(url)
    return parts.path + (f"?{parts.query}" if parts.query else "")


def default_hosts(domain: str) -> list[str]:
    """Default crawl scope for a project domain: the domain and its ``www.`` twin (ADR-035)."""
    host = domain.strip().rstrip(".").lower()
    bare = host.removeprefix("www.")
    return sorted({bare, f"www.{bare}"})


def in_scope(url: str, allowed_hosts: list[str] | frozenset[str]) -> bool:
    """Exact host match against the allowed hosts (no substring tricks)."""
    return host_of(url) in allowed_hosts
