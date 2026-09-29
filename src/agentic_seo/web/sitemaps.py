"""Sitemap location extraction for building a crawl frontier (ADR-035).

Only the ``<loc>`` values of ``<urlset>`` (page URLs) and ``<sitemapindex>`` (child sitemaps).
``lastmod``, ``changefreq``, hreflang alternates and the rest are left in the raw for a future
``SitemapNormalizer`` (not implemented in 1B.2). XML parsing uses the stdlib parser, which
resolves no external entities; entity-expansion limits come from the bundled expat.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from enum import StrEnum


class SitemapKind(StrEnum):
    URLSET = "urlset"
    INDEX = "sitemapindex"


@dataclass(frozen=True)
class SitemapLocations:
    kind: SitemapKind
    locations: list[str]


class SitemapParseError(ValueError):
    pass


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_sitemap_locations(xml: bytes) -> SitemapLocations:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise SitemapParseError(str(exc)) from exc
    root_name = _local(root.tag)
    if root_name == "urlset":
        kind, entry = SitemapKind.URLSET, "url"
    elif root_name == "sitemapindex":
        kind, entry = SitemapKind.INDEX, "sitemap"
    else:
        raise SitemapParseError(f"unexpected sitemap root element {root_name!r}")
    locations: list[str] = []
    for child in root:
        if _local(child.tag) != entry:
            continue
        for leaf in child:
            if _local(leaf.tag) == "loc" and leaf.text and leaf.text.strip():
                locations.append(leaf.text.strip())
    return SitemapLocations(kind=kind, locations=locations)
