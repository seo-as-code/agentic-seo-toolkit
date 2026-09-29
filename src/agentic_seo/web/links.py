"""Link extraction from HTML (ADR-035 N-4, ADR-036).

One extractor serves both the crawl frontier (1B.2, which only uses ``href``) and the normalized
``Link`` model (1B.3a, which also keeps ``tag``, ``rel`` and anchor text), so normalized links are
re-derivable from RAW with exactly the code the crawler used.

Extracted: ``<a href>``, ``<area href>``, ``<link href>`` with ``rel`` canonical, alternate,
next or prev. ``<base href>`` (the first one) sets the base URL. ``rel`` is kept on each link
but the crawler does not use it to decide (robots.txt is the only access control, ADR-035).
Anchor text: the whitespace-collapsed text inside ``<a>…</a>`` (``None`` for ``area``/``link``;
text inside ``<script>``/``<style>`` is ignored).
Not extracted: resources (img, script, css), iframes, meta refresh, JavaScript-built links.
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser

_LINK_RELS = frozenset({"canonical", "alternate", "next", "prev"})
_RAW_TEXT_TAGS = frozenset({"script", "style"})


def collapse_whitespace(text: str) -> str:
    return " ".join(text.split())


@dataclass(frozen=True)
class ExtractedLink:
    href: str  # as written in the HTML (trimmed), unresolved
    tag: str
    rel: tuple[str, ...] = ()
    text: str | None = None  # anchor text for <a>; None otherwise


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.base_href: str | None = None
        self._links: list[tuple[str, str, tuple[str, ...]]] = []
        self._texts: dict[int, list[str]] = {}
        self._open_anchor: int | None = None
        self._raw_text_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name.lower(): (value or "") for name, value in attrs}
        rel = tuple(sorted(values.get("rel", "").lower().split()))
        href = values.get("href", "").strip()
        if tag in _RAW_TEXT_TAGS:
            self._raw_text_depth += 1
        if tag == "base":
            if self.base_href is None and href:
                self.base_href = href
        elif tag == "a":
            self._open_anchor = None
            if href:
                self._links.append((href, tag, rel))
                self._open_anchor = len(self._links) - 1
                self._texts[self._open_anchor] = []
        elif tag == "area":
            if href:
                self._links.append((href, tag, rel))
        elif tag == "link" and href and _LINK_RELS.intersection(rel):
            self._links.append((href, tag, rel))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag in _RAW_TEXT_TAGS:
            self._raw_text_depth -= 1
        if tag == "a":
            self._open_anchor = None

    def handle_endtag(self, tag: str) -> None:
        if tag in _RAW_TEXT_TAGS and self._raw_text_depth > 0:
            self._raw_text_depth -= 1
        elif tag == "a":
            self._open_anchor = None

    def handle_data(self, data: str) -> None:
        if self._open_anchor is not None and self._raw_text_depth == 0:
            self._texts[self._open_anchor].append(data)

    def links(self) -> list[ExtractedLink]:
        return [
            ExtractedLink(
                href=href,
                tag=tag,
                rel=rel,
                text=collapse_whitespace("".join(self._texts[i])) if tag == "a" else None,
            )
            for i, (href, tag, rel) in enumerate(self._links)
        ]


def extract_links(html: str) -> tuple[str | None, list[ExtractedLink]]:
    """``(base_href, links)`` in document order. Tolerates malformed and truncated HTML."""
    parser = _LinkParser()
    parser.feed(html)
    parser.close()
    return parser.base_href, parser.links()
