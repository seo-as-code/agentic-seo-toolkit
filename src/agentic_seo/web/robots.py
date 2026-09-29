"""robots.txt parsing and matching (RFC 9309) (ADR-035).

Why not ``urllib.robotparser``: it applies the *first* matching rule in file order and has no
``*`` / ``$`` wildcards, whereas RFC 9309 §2.2.2 requires the *most specific* (longest) match.

Parsing (RFC 9309 §2.1-2.2):

- lines split on CR, LF or CRLF; ``#`` starts a comment; a UTF-8 BOM is ignored;
- keys are case-insensitive: ``user-agent``, ``allow``, ``disallow``, ``sitemap`` and the
  non-standard ``crawl-delay``; other lines are ignored;
- consecutive ``user-agent`` lines open one group; a ``user-agent`` line after rules opens a
  new group; rules before the first group are ignored;
- ``sitemap`` lines are global (not tied to a group).

Group selection: every group whose user-agent equals the crawler's product token
(case-insensitive) is merged; if none, every ``*`` group is merged; if none, everything is
allowed.

Matching (§2.2.2): ``*`` matches any sequence, a trailing ``$`` anchors the end; the longest
matching pattern wins; on equal length ``allow`` wins; an empty ``disallow`` is no rule;
``/robots.txt`` is always allowed. Patterns that do not start with ``/`` or ``*`` are ignored.

Percent-encoding: rules and URIs are compared in one **canonical form** built by
``canonical_robots_path`` (ADR-035, decision 7). What is RFC 9309 and what is ours:

- **RFC 9309 §2.2.2 (normative):** octets outside ASCII, and those in the RFC 3986 reserved
  range, MUST be percent-encoded before comparison; a percent-encoded ASCII octet in the URI
  MUST be decoded unless it is reserved or outside the unreserved range. Example table:
  ``/foo/bar/%62%61%7A`` is matched as ``/foo/bar/baz``; ``/foo/bar/ツ`` as
  ``/foo/bar/%E3%83%84``; the rule ``/foo/bar?baz=https://foo.bar`` as
  ``/foo/bar?baz=https%3A%2F%2Ffoo.bar``.
- **RFC 9309 §2.2.3 (normative):** ``*`` and ``$`` are special in rules; to match them
  literally a rule uses ``%2A`` and ``%24`` (``/path/file-with-a-%2A.html`` matches the URI
  ``…/file-with-a-*.html``; ``/path/foo-%24`` matches ``…/foo-$``).
- **Our implementation** (applied identically to rules and URIs unless stated):

  1. non-ASCII → UTF-8 escapes; hex digits upper-cased; escapes of unreserved characters
     decoded (``%62`` → ``b``). This follows the RFC; we also apply the decoding to rules,
     so a rule written with escapes (table row 5) matches the decoded URI;
  2. escapes of reserved characters are kept (``%2F`` in a path is not ``/``), as the RFC says;
  3. in the **URI**, literal ``*`` → ``%2A`` and ``$`` → ``%24``; in the **rule**, ``*`` stays a
     wildcard, a trailing ``$`` stays the end anchor, and any other ``$`` becomes ``%24``
     (§2.2.3). ``%2A`` and ``%24`` in a rule are therefore always literal;
  4. **interpretation, not a literal quote of the RFC:** in the query component (after the
     first ``?``), the general delimiters ``:`` ``/`` ``?`` ``@`` ``[`` ``]`` are
     percent-encoded on both sides, while the query structure (``=``, ``&``, ``;`` and the
     other sub-delimiters) is left as is. The RFC text says reserved octets MUST be encoded,
     but its own table keeps the path ``/``, the first ``?`` and ``=`` unencoded; this is the
     narrowest rule we found that reproduces every row of the table without breaking
     ``?a=b&c=d``. Consequence: a rule cannot match a literal ``/`` inside a query value
     (``/*/x`` does not match ``/a?next=/x``), because that ``/`` is compared as ``%2F``.

  Longest match (§2.2.2, "most octets") is measured on the canonical rule.

Availability (§2.3.1), applied by ``RobotsPolicy.from_response``:

- 2xx → parse the body;
- 4xx → "unavailable": everything allowed, **except 429**, treated as unreachable (a
  deliberately conservative choice, as Google does);
- 5xx, or no response at all (transport failure) → "unreachable": everything disallowed;
- redirects are followed by the caller; more than 5 → unavailable (everything allowed).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from agentic_seo.web.urls import normalize_percent_encoding

MAX_ROBOTS_REDIRECTS = 5

_QUERY_DATA_DELIMITERS = {":": "%3A", "/": "%2F", "?": "%3F", "@": "%40", "[": "%5B", "]": "%5D"}


def canonical_robots_path(text: str, *, rule: bool) -> str:
    """Canonical comparison form of a rule (``rule=True``) or of a URI path + query.

    See the module docstring: steps 1-3 follow RFC 9309; step 4 (query delimiters) is our
    interpretation of the RFC's example table.
    """
    text = normalize_percent_encoding(text)
    anchored = rule and text.endswith("$")
    if anchored:
        text = text[:-1]
    path, separator, query = text.partition("?")

    def encode(segment: str, in_query: bool) -> str:
        out: list[str] = []
        for char in segment:
            if char == "*" and not rule:
                out.append("%2A")
            elif char == "$":
                out.append("%24")
            elif in_query and char in _QUERY_DATA_DELIMITERS:
                out.append(_QUERY_DATA_DELIMITERS[char])
            else:
                out.append(char)
        return "".join(out)

    canonical = encode(path, False) + (separator + encode(query, True) if separator else "")
    return canonical + ("$" if anchored else "")


class RobotsAvailability(StrEnum):
    PARSED = "parsed"
    UNAVAILABLE = "unavailable"  # 4xx (not 429) or too many redirects: allow all
    UNREACHABLE = "unreachable"  # 5xx, 429 or transport failure: disallow all


@dataclass(frozen=True)
class RobotsRule:
    allow: bool
    pattern: str


@dataclass
class RobotsGroup:
    user_agents: list[str] = field(default_factory=list)
    rules: list[RobotsRule] = field(default_factory=list)
    crawl_delay: float | None = None


@dataclass
class RobotsFile:
    groups: list[RobotsGroup] = field(default_factory=list)
    sitemaps: list[str] = field(default_factory=list)


def _lines(text: str) -> list[str]:
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def parse_robots(content: bytes | str) -> RobotsFile:
    text = content.decode("utf-8", errors="replace") if isinstance(content, bytes) else content
    text = text.removeprefix("﻿")
    robots = RobotsFile()
    current: RobotsGroup | None = None
    in_agents = False
    for line in _lines(text):
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if current is None or not in_agents:
                current = RobotsGroup()
                robots.groups.append(current)
            current.user_agents.append(value.lower())
            in_agents = True
        elif key in ("allow", "disallow"):
            in_agents = False
            if current is None or not value or not value.startswith(("/", "*")):
                continue
            current.rules.append(RobotsRule(allow=key == "allow", pattern=canonical_robots_path(value, rule=True)))
        elif key == "crawl-delay":
            in_agents = False
            if current is None:
                continue
            try:
                delay = float(value)
            except ValueError:
                continue
            if delay >= 0:
                current.crawl_delay = delay
        elif key == "sitemap":
            if value:
                robots.sitemaps.append(value)
    return robots


def pattern_matches(pattern: str, path: str) -> bool:
    """RFC 9309 wildcard match of ``pattern`` against the start of ``path`` (linear-time greedy)."""
    anchored = pattern.endswith("$")
    pattern = pattern[:-1] if anchored else pattern + "*"
    p = s = 0
    star_p = -1
    star_s = 0
    while s < len(path):
        if p < len(pattern) and pattern[p] == "*":
            star_p, star_s = p, s
            p += 1
        elif p < len(pattern) and pattern[p] == path[s]:
            p += 1
            s += 1
        elif star_p >= 0:
            p = star_p + 1
            star_s += 1
            s = star_s
        else:
            return False
    while p < len(pattern) and pattern[p] == "*":
        p += 1
    return p == len(pattern)


@dataclass(frozen=True)
class RobotsPolicy:
    """The rules that apply to one product token on one origin."""

    availability: RobotsAvailability
    rules: tuple[RobotsRule, ...] = ()
    crawl_delay: float | None = None
    sitemaps: tuple[str, ...] = ()

    @classmethod
    def for_agent(cls, robots: RobotsFile, product_token: str) -> RobotsPolicy:
        token = product_token.lower()
        groups = [g for g in robots.groups if token in g.user_agents]
        if not groups:
            groups = [g for g in robots.groups if "*" in g.user_agents]
        rules = tuple(rule for g in groups for rule in g.rules)
        delays = [g.crawl_delay for g in groups if g.crawl_delay is not None]
        return cls(
            availability=RobotsAvailability.PARSED,
            rules=rules,
            crawl_delay=max(delays) if delays else None,
            sitemaps=tuple(robots.sitemaps),
        )

    @classmethod
    def from_response(cls, status_code: int | None, body: bytes, product_token: str) -> RobotsPolicy:
        """Policy from the final robots.txt response; ``status_code=None`` = no response at all."""
        if status_code is None or status_code == 429 or status_code >= 500:
            return cls(availability=RobotsAvailability.UNREACHABLE)
        if 200 <= status_code < 300:
            return cls.for_agent(parse_robots(body), product_token)
        return cls(availability=RobotsAvailability.UNAVAILABLE)

    @classmethod
    def too_many_redirects(cls) -> RobotsPolicy:
        return cls(availability=RobotsAvailability.UNAVAILABLE)

    def allows(self, path_and_query: str) -> bool:
        if self.availability is RobotsAvailability.UNREACHABLE:
            return False
        if self.availability is RobotsAvailability.UNAVAILABLE:
            return True
        target = canonical_robots_path(path_and_query, rule=False) or "/"
        if target == "/robots.txt":
            return True
        best: RobotsRule | None = None
        for rule in self.rules:
            if not pattern_matches(rule.pattern, target):
                continue
            if (
                best is None
                or len(rule.pattern) > len(best.pattern)
                or (len(rule.pattern) == len(best.pattern) and rule.allow)
            ):
                best = rule
        return best is None or best.allow


def product_token(user_agent: str) -> str:
    """Product token of a user-agent string: ``"name/1.0 (…)"`` → ``"name"`` (RFC 9309 §2.2.1)."""
    return user_agent.strip().split("/", 1)[0].split(" ", 1)[0]
