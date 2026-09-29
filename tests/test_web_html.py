"""agentic_seo.web.html and web.http_headers: pure, deterministic extraction (ADR-036, 1B.3a)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from agentic_seo.web.html import extract_document
from agentic_seo.web.http_headers import parse_content_type, parse_http_date, parse_link_header, parse_x_robots_tag
from agentic_seo.web.links import extract_links

PAGE = """<!doctype html>
<html lang="es-ES"><head>
  <title>  Main   title </title>
  <title>Second &amp; title</title>
  <base href="https://example.com/dir/">
  <meta name="description" content="  A   description ">
  <meta name="robots" content="noindex, NOFOLLOW">
  <meta name="googlebot" content="nosnippet">
  <meta name="viewport" content="width=device-width">
  <meta http-equiv="refresh" content="5; url=/other">
  <link rel="canonical" href="/canon">
  <link rel="canonical" href="https://example.com/second-canon">
  <link rel="alternate" hreflang="en" href="/en/">
  <link rel="alternate" type="application/rss+xml" href="/feed">
  <link rel="next" href="?page=2"><link rel="prev" href="?page=0">
  <link rel="amphtml" href="/amp">
  <script>var t = "<title>not a title</title>";</script>
</head><body>
  <svg><title>icon title</title></svg>
  <h1>Heading <em>one</em></h1>
  <h2>Two</h2><h3>Three</h3>
  <a href="/a">  Anchor
     text </a><a href="/b"><img alt="img"></a><area href="/map">
  <a href="mailto:team@example.com">mail</a>
</body></html>"""


def test_extract_document_fields() -> None:
    doc = extract_document(PAGE)
    assert doc.titles == ["Main title", "Second & title"]  # the <svg><title> and script text do not count
    assert doc.meta_descriptions == ["A description"]
    assert doc.meta_robots == [("robots", "noindex, NOFOLLOW"), ("googlebot", "nosnippet")]
    assert doc.canonicals == ["/canon", "https://example.com/second-canon"]
    assert doc.hreflang == [("en", "/en/")]
    assert doc.rel_next == ["?page=2"] and doc.rel_prev == ["?page=0"]
    assert doc.amphtml == ["/amp"]
    assert doc.headings == [(1, "Heading one"), (2, "Two"), (3, "Three")]
    assert doc.html_lang == "es-ES"
    assert doc.base_href == "https://example.com/dir/"
    assert doc.meta_refresh == "5; url=/other"


def test_document_links_are_the_frontier_extractor_output() -> None:
    doc = extract_document(PAGE)
    base, links = extract_links(PAGE)
    assert (doc.base_href, doc.links) == (base, links)
    anchors = [(link.tag, link.href, link.text) for link in doc.links if link.tag == "a"]
    assert anchors == [("a", "/a", "Anchor text"), ("a", "/b", ""), ("a", "mailto:team@example.com", "mail")]
    # 6 relevant <link> (2 canonical, 2 alternate, next, prev) + 1 <area>: no anchor text
    assert [link.text for link in doc.links if link.tag != "a"] == [None] * 7


def test_extraction_is_deterministic_and_tolerates_truncation() -> None:
    assert extract_document(PAGE) == extract_document(PAGE)
    cut = extract_document(PAGE[: PAGE.index("Main") + 4])  # cut inside the first <title>
    assert cut.titles == ["Main"]  # the open element counts with the text seen
    assert cut.headings == []


def test_absence_is_observed_when_nothing_is_there() -> None:
    doc = extract_document("<html><body><p>no head</p></body></html>")
    assert doc.titles == [] and doc.meta_descriptions == [] and doc.canonicals == []
    assert doc.html_lang is None and doc.base_href is None and doc.meta_refresh is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("noindex, nofollow", (None, ["noindex", "nofollow"])),
        ("googlebot: NOINDEX", ("googlebot", ["noindex"])),
        ("unavailable_after: 25 Jun 2010 15:00:00 PST", (None, ["unavailable_after: 25 jun 2010 15:00:00 pst"])),
        ("max-snippet:20, noarchive", (None, ["max-snippet:20", "noarchive"])),
        ("otherbot: max-snippet:5", ("otherbot", ["max-snippet:5"])),
        ("", (None, [])),
    ],
)
def test_parse_x_robots_tag(value: str, expected: tuple[str | None, list[str]]) -> None:
    assert parse_x_robots_tag(value) == expected


def test_parse_link_header() -> None:
    value = (
        '<https://example.com/c>; rel="canonical", '
        '<https://example.com/en>; rel="alternate"; hreflang="en", <a,b>; rel=next'
    )
    assert parse_link_header(value) == [
        ("https://example.com/c", ["canonical"], None),
        ("https://example.com/en", ["alternate"], "en"),
        ("a,b", ["next"], None),
    ]
    assert parse_link_header("garbage") == []


def test_parse_content_type_and_date() -> None:
    assert parse_content_type("Text/HTML; Charset=ISO-8859-1") == ("text/html", "iso-8859-1")
    assert parse_content_type(None) == (None, None)
    assert parse_content_type("application/pdf") == ("application/pdf", None)
    assert parse_http_date("Wed, 30 Sep 2026 10:00:00 GMT") == datetime(2026, 9, 30, 10, 0, tzinfo=UTC)
    assert parse_http_date("not a date") is None
    assert parse_http_date(None) is None
