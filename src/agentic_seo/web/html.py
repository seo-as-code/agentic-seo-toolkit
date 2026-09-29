"""Deterministic extraction of document facts from HTML (ADR-036, 1B.3a).

Pure functions: same input string → same output. Extraction only: no metrics (no word counts,
lengths, readability), no judgments (no indexability), no content sniffing (the caller decides
from the declared media type whether a body is HTML).

Rules (applied anywhere in the document, head or body; relevance is an analysis decision):

- ``titles``: text of every ``<title>`` outside ``<svg>``, whitespace-collapsed, in order;
- ``meta_descriptions``: ``content`` of every ``<meta name="description">``;
- ``meta_robots``: ``(name, content)`` of every ``<meta name=…>`` whose name is ``robots`` or one
  of ``ROBOTS_META_NAMES`` (a declared, closed list of crawler tokens);
- ``canonicals`` / ``rel_next`` / ``rel_prev`` / ``amphtml``: ``href`` of ``<link>`` with that
  ``rel`` token (``rel`` may hold several tokens);
- ``hreflang``: ``(hreflang, href)`` of ``<link rel="alternate" hreflang=…>``;
- ``headings``: ``(level, text)`` of ``<h1>``…``<h6>``, whitespace-collapsed, in order;
- ``html_lang``: ``lang`` of the first ``<html>``; ``base_href``: first ``<base href>``;
- ``meta_refresh``: ``content`` of the first ``<meta http-equiv="refresh">``;
- ``links``: ``web.links.extract_links`` (the crawler's own frontier extractor, N-4).

Text inside ``<script>``/``<style>`` never counts. HTML entities are decoded by ``html.parser``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser

from agentic_seo.web.links import ExtractedLink, collapse_whitespace, extract_links

ROBOTS_META_NAMES = frozenset(
    {
        "googlebot",
        "googlebot-news",
        "googlebot-image",
        "bingbot",
        "msnbot",
        "yandex",
        "baiduspider",
        "duckduckbot",
        "applebot",
    }
)
"""Bot-specific ``<meta name>`` values recorded as robots directives besides ``robots``."""

_RAW_TEXT_TAGS = frozenset({"script", "style"})
_HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


@dataclass
class ExtractedDocument:
    titles: list[str] = field(default_factory=list)
    meta_descriptions: list[str] = field(default_factory=list)
    meta_robots: list[tuple[str, str]] = field(default_factory=list)  # (name, content)
    canonicals: list[str] = field(default_factory=list)
    hreflang: list[tuple[str, str]] = field(default_factory=list)  # (hreflang, href)
    headings: list[tuple[int, str]] = field(default_factory=list)
    html_lang: str | None = None
    base_href: str | None = None
    meta_refresh: str | None = None
    rel_next: list[str] = field(default_factory=list)
    rel_prev: list[str] = field(default_factory=list)
    amphtml: list[str] = field(default_factory=list)
    links: list[ExtractedLink] = field(default_factory=list)


class _DocumentParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.doc = ExtractedDocument()
        self._svg_depth = 0
        self._raw_text_depth = 0
        self._title: list[str] | None = None
        self._heading: tuple[int, list[str]] | None = None
        self._seen_html = False
        self._seen_refresh = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name.lower(): (value or "") for name, value in attrs}
        if tag in _RAW_TEXT_TAGS:
            self._raw_text_depth += 1
        elif tag == "svg":
            self._svg_depth += 1
        elif tag == "html" and not self._seen_html:
            self._seen_html = True
            lang = values.get("lang", "").strip()
            self.doc.html_lang = lang or None
        elif tag == "title" and self._svg_depth == 0:
            self._title = []
        elif tag in _HEADINGS:
            self._heading = (_HEADINGS[tag], [])
        elif tag == "meta":
            self._meta(values)
        elif tag == "link":
            self._link(values)

    def _meta(self, values: dict[str, str]) -> None:
        name = values.get("name", "").strip().lower()
        content = values.get("content", "")
        if name == "description" and "content" in values:
            self.doc.meta_descriptions.append(collapse_whitespace(content))
        elif (name == "robots" or name in ROBOTS_META_NAMES) and "content" in values:
            self.doc.meta_robots.append((name, content))
        elif values.get("http-equiv", "").strip().lower() == "refresh" and not self._seen_refresh:
            self._seen_refresh = True
            self.doc.meta_refresh = content.strip()

    def _link(self, values: dict[str, str]) -> None:
        href = values.get("href", "").strip()
        if not href:
            return
        rel = set(values.get("rel", "").lower().split())
        if "canonical" in rel:
            self.doc.canonicals.append(href)
        if "alternate" in rel and values.get("hreflang", "").strip():
            self.doc.hreflang.append((values["hreflang"].strip(), href))
        if "next" in rel:
            self.doc.rel_next.append(href)
        if "prev" in rel:
            self.doc.rel_prev.append(href)
        if "amphtml" in rel:
            self.doc.amphtml.append(href)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in _RAW_TEXT_TAGS:
            self._raw_text_depth = max(0, self._raw_text_depth - 1)
        elif tag == "svg":
            self._svg_depth = max(0, self._svg_depth - 1)
        elif tag == "title" and self._title is not None:
            self.doc.titles.append(collapse_whitespace("".join(self._title)))
            self._title = None
        elif tag in _HEADINGS and self._heading is not None and self._heading[0] == _HEADINGS[tag]:
            level, parts = self._heading
            self.doc.headings.append((level, collapse_whitespace("".join(parts))))
            self._heading = None

    def handle_data(self, data: str) -> None:
        if self._raw_text_depth:
            return
        if self._title is not None:
            self._title.append(data)
        if self._heading is not None:
            self._heading[1].append(data)

    def finish(self) -> ExtractedDocument:
        # an element left open by truncated or malformed HTML still counts with the text seen
        if self._title is not None:
            self.doc.titles.append(collapse_whitespace("".join(self._title)))
        if self._heading is not None:
            self.doc.headings.append((self._heading[0], collapse_whitespace("".join(self._heading[1]))))
        return self.doc


def extract_document(html: str) -> ExtractedDocument:
    parser = _DocumentParser()
    parser.feed(html)
    parser.close()
    doc = parser.finish()
    doc.base_href, doc.links = extract_links(html)
    return doc
