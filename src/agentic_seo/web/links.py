"""Link extraction from HTML for building a crawl frontier (ADR-035, N-4).

This is **not** the normalised link model: it only lists candidate URLs to request. The future
``LinkEdge`` (D-1 still open) will be re-derived from the stored raw by a normalizer.

Extracted: ``<a href>``, ``<area href>``, ``<link href>`` with ``rel`` canonical, alternate,
next or prev. ``<base href>`` (the first one) sets the base URL. ``rel`` is kept on each link
but the crawler does not use it to decide (robots.txt is the only access control, ADR-035).
Not extracted: resources (img, script, css), iframes, meta refresh, JavaScript-built links.
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser

_LINK_RELS = frozenset({"canonical", "alternate", "next", "prev"})


@dataclass(frozen=True)
class ExtractedLink:
    href: str  # as written in the HTML, unresolved
    tag: str
    rel: tuple[str, ...] = ()


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.base_href: str | None = None
        self.links: list[ExtractedLink] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name.lower(): (value or "") for name, value in attrs}
        rel = tuple(sorted(values.get("rel", "").lower().split()))
        href = values.get("href", "").strip()
        if tag == "base":
            if self.base_href is None and href:
                self.base_href = href
        elif tag in ("a", "area"):
            if href:
                self.links.append(ExtractedLink(href=href, tag=tag, rel=rel))
        elif tag == "link" and href and _LINK_RELS.intersection(rel):
            self.links.append(ExtractedLink(href=href, tag=tag, rel=rel))

    handle_startendtag = handle_starttag


def extract_links(html: str) -> tuple[str | None, list[ExtractedLink]]:
    """``(base_href, links)`` in document order. Tolerates malformed and truncated HTML."""
    parser = _LinkParser()
    parser.feed(html)
    parser.close()
    return parser.base_href, parser.links
