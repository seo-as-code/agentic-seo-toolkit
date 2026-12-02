"""agentic_seo.web: URL normalisation, robots.txt (RFC 9309), links, sitemaps, content (ADR-035).

Robots cases come from RFC 9309 §2.2.2 and the public documentation of how Google interprets
robots.txt (path matching examples and precedence examples). Synthetic data only.
"""

from __future__ import annotations

import gzip
import time
import zlib

import pytest

from agentic_seo.web.content import (
    ContentDecodingError,
    charset,
    decode_content_encoding,
    decode_text,
    gunzip_if_gzip,
    media_type,
)
from agentic_seo.web.links import extract_links
from agentic_seo.web.robots import (
    RobotsAvailability,
    RobotsPolicy,
    parse_robots,
    pattern_matches,
    product_token,
)
from agentic_seo.web.sitemaps import SitemapKind, SitemapParseError, parse_sitemap_locations
from agentic_seo.web.urls import (
    default_hosts,
    in_scope,
    normalize_url,
    origin_of,
    path_and_query,
    remove_dot_segments,
)

TOKEN = "agentic-seo-toolkit"


def policy(robots_txt: str, token: str = TOKEN) -> RobotsPolicy:
    return RobotsPolicy.for_agent(parse_robots(robots_txt), token)


def allowed(robots_txt: str, path: str, token: str = TOKEN) -> bool:
    return policy(robots_txt, token).allows(path)


# -- URL normalisation ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("HTTP://Example.COM/a", "http://example.com/a"),
        ("https://example.com", "https://example.com/"),
        ("https://example.com:443/a", "https://example.com/a"),
        ("http://example.com:80/a", "http://example.com/a"),
        ("http://example.com:8080/a", "http://example.com:8080/a"),
        ("https://example.com/a#section", "https://example.com/a"),
        ("https://example.com/a/./b/../c", "https://example.com/a/c"),
        ("https://example.com/%7euser/%3c", "https://example.com/~user/%3C"),
        ("https://example.com/a b", "https://example.com/a%20b"),
        ("https://example.com/café", "https://example.com/caf%C3%A9"),
        ("https://example.com/a?b=2&a=1", "https://example.com/a?b=2&a=1"),  # query order kept
        ("https://example.com/a?", "https://example.com/a"),
        ("https://example.com./a/", "https://example.com/a/"),  # trailing slash kept
        ("https://bücher.example/", "https://xn--bcher-kva.example/"),
        ("https://example.com/100%", "https://example.com/100%25"),
    ],
)
def test_normalize_url(raw: str, expected: str) -> None:
    assert normalize_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["mailto:a@example.com", "javascript:void(0)", "ftp://example.com/", "", "https://user:pw@example.com/", "/rel"],
)
def test_non_crawlable_urls_are_rejected(raw: str) -> None:
    assert normalize_url(raw) is None


def test_relative_urls_resolve_against_base() -> None:
    assert normalize_url("../b?x=1#f", "https://example.com/a/c/d") == "https://example.com/a/b?x=1"
    assert normalize_url("//example.com/x", "https://example.com/") == "https://example.com/x"


def test_remove_dot_segments() -> None:
    assert remove_dot_segments("/a/b/c/./../../g") == "/a/g"
    assert remove_dot_segments("/..") == "/"
    assert remove_dot_segments("/a/.") == "/a/"


def test_scope_is_exact_host_match() -> None:
    hosts = frozenset(default_hosts("example.com"))
    assert hosts == {"example.com", "www.example.com"}
    assert default_hosts("www.example.com") == ["example.com", "www.example.com"]
    assert in_scope("https://www.example.com/a", hosts)
    assert not in_scope("https://blog.example.com/", hosts)
    # the substring bug of the old crawler (``replace("www.", "")``) cannot happen here
    assert not in_scope("https://notwww.example.com.evil.org/", hosts)
    assert not in_scope("https://example.com.evil.org/", hosts)


def test_origin_and_path() -> None:
    assert origin_of("https://example.com:8443/a?b=1") == "https://example.com:8443"
    assert path_and_query("https://example.com/a?b=1") == "/a?b=1"


# -- robots.txt: matching (RFC 9309 §2.2.2 and documented examples) ------------------------------


@pytest.mark.parametrize(
    ("rule", "path", "matches"),
    [
        ("/", "/anything", True),
        ("/*", "/anything", True),
        ("/fish", "/fish", True),
        ("/fish", "/fish.html", True),
        ("/fish", "/fish/salmon.html", True),
        ("/fish", "/fishheads/yummy.html", True),
        ("/fish", "/fish.php?id=anything", True),
        ("/fish", "/Fish.asp", False),  # case-sensitive
        ("/fish", "/catfish", False),
        ("/fish", "/?id=fish", False),
        ("/fish*", "/fishheads", True),
        ("/fish/", "/fish/salmon", True),
        ("/fish/", "/fish", False),
        ("/fish/", "/fish.html", False),
        ("/*.php", "/index.php", True),
        ("/*.php", "/folder/filename.php?parameters", True),
        ("/*.php", "/folder/any.php.file.html", True),
        ("/*.php", "/", False),
        ("/*.php", "/windows.PHP", False),
        ("/*.php$", "/filename.php", True),
        ("/*.php$", "/folder/filename.php", True),
        ("/*.php$", "/filename.php?parameters", False),
        ("/*.php$", "/filename.php/", False),
        ("/*.php$", "/filename.php5", False),
        ("/fish*.php", "/fish.php", True),
        ("/fish*.php", "/fishheads/catfish.php?parameters", True),
        ("/fish*.php", "/Fish.PHP", False),
        ("/a$b", "/a$b/c", True),  # a '$' that is not last is a literal
    ],
)
def test_pattern_matching(rule: str, path: str, matches: bool) -> None:
    assert pattern_matches(rule, path) is matches


@pytest.mark.parametrize(
    ("robots_txt", "path", "expected"),
    [
        ("user-agent: *\nallow: /p\ndisallow: /", "/page", True),  # longest match wins
        ("user-agent: *\nallow: /folder\ndisallow: /folder", "/folder/page", True),  # tie → allow
        ("user-agent: *\nallow: /page\ndisallow: /*.htm", "/page.htm", False),  # /*.htm is longer
        ("user-agent: *\nallow: /$\ndisallow: /", "/", True),
        ("user-agent: *\nallow: /$\ndisallow: /", "/page.htm", False),
        ("user-agent: *\ndisallow: /\nallow: /public/", "/public/a", True),  # order does not matter
        ("user-agent: *\ndisallow:", "/anything", True),  # empty disallow is no rule
        ("user-agent: *\ndisallow: /", "/robots.txt", True),  # robots.txt always allowed
        ("user-agent: *\ndisallow: private", "/private", True),  # invalid pattern ignored
    ],
)
def test_precedence(robots_txt: str, path: str, expected: bool) -> None:
    assert allowed(robots_txt, path) is expected


def test_longest_match_does_not_depend_on_the_python_version() -> None:
    """Documents why the toolkit does not use urllib.robotparser.

    Older CPython releases apply the first matching rule instead of the longest one (RFC 9309 §2.2.2);
    newer releases fixed it. The toolkit's own parser gives the RFC answer on every Python version.
    """
    from urllib.robotparser import RobotFileParser

    parser = RobotFileParser()
    parser.parse(["User-agent: *", "Disallow: /", "Allow: /public/"])
    stdlib_answer = parser.can_fetch(TOKEN, "https://example.com/public/a")
    assert stdlib_answer in (True, False)  # False on older releases (first match), True on fixed ones
    assert allowed("user-agent: *\ndisallow: /\nallow: /public/", "/public/a") is True


# -- robots.txt: groups and parsing ---------------------------------------------------------------


def test_specific_group_overrides_wildcard_and_matching_is_case_insensitive() -> None:
    txt = "User-Agent: *\nDisallow: /\n\nUser-Agent: Agentic-SEO-Toolkit\nDisallow: /private\n"
    assert allowed(txt, "/public")
    assert not allowed(txt, "/private")
    assert not allowed(txt, "/public", token="otherbot")


def test_groups_for_the_same_agent_are_merged() -> None:
    txt = "user-agent: agentic-seo-toolkit\ndisallow: /a\n\nuser-agent: agentic-seo-toolkit\ndisallow: /b\n"
    assert not allowed(txt, "/a")
    assert not allowed(txt, "/b")
    assert allowed(txt, "/c")


def test_consecutive_user_agent_lines_share_one_group() -> None:
    txt = "user-agent: otherbot\nuser-agent: agentic-seo-toolkit\ndisallow: /shared\n"
    assert not allowed(txt, "/shared")
    assert not allowed(txt, "/shared", token="otherbot")


def test_rules_before_any_group_are_ignored_and_no_group_allows_all() -> None:
    assert allowed("disallow: /\n", "/x")
    assert allowed("user-agent: otherbot\ndisallow: /\n", "/x")


def test_comments_line_endings_bom_and_unknown_lines() -> None:
    txt = "﻿User-agent: * # everyone\r\nDisallow: /tmp # temp\rNoindex: /x\nfoo bar\n"
    assert not allowed(txt, "/tmp/file")
    assert allowed(txt, "/x")


def test_crawl_delay_and_sitemaps() -> None:
    txt = "user-agent: *\ncrawl-delay: 2.5\nsitemap: https://example.com/sitemap.xml\n"
    pol = policy(txt)
    assert pol.crawl_delay == 2.5
    assert pol.sitemaps == ("https://example.com/sitemap.xml",)
    assert policy("user-agent: *\ncrawl-delay: soon\n").crawl_delay is None


def test_percent_encoding_is_compared_after_normalisation() -> None:
    assert not allowed("user-agent: *\ndisallow: /foo/bar/ツ", "/foo/bar/%E3%83%84")
    assert not allowed("user-agent: *\ndisallow: /a%3cb", "/a%3Cb")
    assert not allowed("user-agent: *\ndisallow: /%7Euser", "/~user")


@pytest.mark.parametrize(
    ("status", "availability", "allows"),
    [
        (200, RobotsAvailability.PARSED, False),
        (404, RobotsAvailability.UNAVAILABLE, True),
        (403, RobotsAvailability.UNAVAILABLE, True),
        (429, RobotsAvailability.UNREACHABLE, False),
        (500, RobotsAvailability.UNREACHABLE, False),
        (503, RobotsAvailability.UNREACHABLE, False),
        (None, RobotsAvailability.UNREACHABLE, False),
    ],
)
def test_availability_from_status(status: int | None, availability: RobotsAvailability, allows: bool) -> None:
    pol = RobotsPolicy.from_response(status, b"user-agent: *\ndisallow: /x", TOKEN)
    assert pol.availability is availability
    assert pol.allows("/x") is allows


def test_too_many_redirects_is_unavailable() -> None:
    assert RobotsPolicy.too_many_redirects().allows("/anything")


def test_matching_is_not_exponential() -> None:
    start = time.perf_counter()
    assert not pattern_matches("/*a*a*a*a*a*a*a*a*b", "/" + "a" * 5000)
    assert time.perf_counter() - start < 1.0


def test_product_token() -> None:
    assert product_token("agentic-seo-toolkit/0.1.0 (+info)") == "agentic-seo-toolkit"
    assert product_token("Bot") == "Bot"


# -- links, sitemaps, content ----------------------------------------------------------------------


def test_extract_links() -> None:
    html = (
        '<html><head><base href="https://example.com/dir/"><link rel="canonical" href="/c">'
        '<link rel="stylesheet" href="/s.css"></head><body>'
        '<a href="a.html">A</a><a href="/b" rel="nofollow">B</a><a>none</a>'
        '<area href="/map"><img src="/i.png"><a href="  /spaced  ">'
    )
    base, links = extract_links(html)
    assert base == "https://example.com/dir/"
    assert [(link.tag, link.href) for link in links] == [
        ("link", "/c"),
        ("a", "a.html"),
        ("a", "/b"),
        ("area", "/map"),
        ("a", "/spaced"),
    ]
    assert links[2].rel == ("nofollow",)


def test_extract_links_tolerates_truncated_html() -> None:
    _, links = extract_links('<a href="/one">1</a><a href="/tw')
    assert [link.href for link in links] == ["/one"]


URLSET = (
    b'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    b"<url><loc> https://example.com/a </loc><lastmod>2026-09-01</lastmod></url>"
    b"<url><loc>https://example.com/b</loc></url></urlset>"
)
INDEX = (
    b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    b"<sitemap><loc>https://example.com/s1.xml</loc></sitemap></sitemapindex>"
)


def test_parse_sitemaps() -> None:
    found = parse_sitemap_locations(URLSET)
    assert found.kind is SitemapKind.URLSET
    assert found.locations == ["https://example.com/a", "https://example.com/b"]
    index = parse_sitemap_locations(INDEX)
    assert index.kind is SitemapKind.INDEX and index.locations == ["https://example.com/s1.xml"]
    with pytest.raises(SitemapParseError):
        parse_sitemap_locations(b"<html>not a sitemap</html>")
    with pytest.raises(SitemapParseError):
        parse_sitemap_locations(b"<urlset><url>")


def test_sitemap_parser_does_not_resolve_external_entities() -> None:
    xml = (
        b'<?xml version="1.0"?><!DOCTYPE urlset [<!ENTITY ext SYSTEM "file:///etc/passwd">]>'
        b"<urlset><url><loc>&ext;</loc></url></urlset>"
    )
    with pytest.raises(SitemapParseError):
        parse_sitemap_locations(xml)


def test_content_decoding_is_bounded() -> None:
    data = b"x" * 1000
    assert decode_content_encoding(gzip.compress(data), "gzip", 2000) == data
    assert decode_content_encoding(zlib.compress(data), "deflate", 2000) == data
    raw_deflate = zlib.compressobj(wbits=-zlib.MAX_WBITS)
    assert decode_content_encoding(raw_deflate.compress(data) + raw_deflate.flush(), "deflate", 2000) == data
    assert decode_content_encoding(data, None, 10) == data  # identity is never cut: already bounded
    with pytest.raises(ContentDecodingError, match="exceeds"):
        decode_content_encoding(gzip.compress(b"0" * 100_000), "gzip", 1000)  # compression bomb
    with pytest.raises(ContentDecodingError):
        decode_content_encoding(data, "br", 2000)
    assert gunzip_if_gzip(gzip.compress(URLSET), 10_000) == URLSET
    assert gunzip_if_gzip(URLSET, 10_000) == URLSET


def test_media_type_and_charset() -> None:
    assert media_type("Text/HTML; charset=ISO-8859-1") == "text/html"
    assert charset("text/html; charset=ISO-8859-1") == "iso-8859-1"
    assert charset(None) == "utf-8"
    assert decode_text("café".encode("latin-1"), "text/html; charset=latin-1") == "café"
    assert decode_text(b"\xff", "text/html; charset=unknown-charset") == "�"


# -- robots.txt: percent-encoding and special characters (RFC 9309 §2.2.2-2.2.3, ADR-035 decision 7) ---


def decision(rule: str, kind: str, url: str) -> bool:
    """True if ``url`` may be fetched when the only matching candidate is ``kind: rule``.

    ``allow`` rules are tested under a blanket ``disallow: /``, so the URL is allowed only if the
    ``allow`` rule itself matches it. The URL goes through the crawler's own path: normalize_url →
    path_and_query → RobotsPolicy.allows.
    """
    robots_txt = (
        f"user-agent: *\ndisallow: {rule}\n" if kind == "disallow" else f"user-agent: *\ndisallow: /\nallow: {rule}\n"
    )
    normalized = normalize_url(url)
    assert normalized is not None
    return policy(robots_txt).allows(path_and_query(normalized))


# (rule, URI, the rule matches the URI). Rows marked DIVERGED failed before the ADR-035 fix.
RFC_CASES = [
    # §2.2.2 table, row 1
    ("/foo/bar?baz=quz", "https://example.com/foo/bar?baz=quz", True),
    # §2.2.2 table, row 2 (DIVERGED: literal ':' '/' in the rule vs encoded in the URI)
    ("/foo/bar?baz=https://foo.bar", "https://example.com/foo/bar?baz=https%3A%2F%2Ffoo.bar", True),
    ("/foo/bar?baz=https://foo.bar", "https://example.com/foo/bar?baz=https://foo.bar", True),
    ("/foo/bar?baz=https%3A%2F%2Ffoo.bar", "https://example.com/foo/bar?baz=https://foo.bar", True),
    # §2.2.2 table, row 3 (non-ASCII in the rule)
    ("/foo/bar/ツ", "https://example.com/foo/bar/%E3%83%84", True),
    # §2.2.2 table, row 4
    ("/foo/bar/%E3%83%84", "https://example.com/foo/bar/%E3%83%84", True),
    ("/foo/bar/%e3%83%84", "https://example.com/foo/bar/%E3%83%84", True),  # hex case is not significant
    # §2.2.2 table, row 5 (escaped unreserved characters are decoded)
    ("/foo/bar/%62%61%7A", "https://example.com/foo/bar/%62%61%7A", True),
    ("/foo/bar/%62%61%7A", "https://example.com/foo/bar/baz", True),
    ("/foo/bar/baz", "https://example.com/foo/bar/%62%61%7A", True),
    # §2.2.3 (DIVERGED: %2A / %24 in the rule are the literal characters)
    ("/path/file-with-a-%2A.html", "https://www.example.com/path/file-with-a-*.html", True),
    ("/path/foo-%24", "https://www.example.com/path/foo-$", True),
    # %2A / %24 are literals, never wildcards or anchors
    ("/path/file-with-a-%2A.html", "https://www.example.com/path/file-with-a-X.html", False),
    ("/path/foo-%24", "https://www.example.com/path/foo-", False),
    ("/path/foo-%24", "https://www.example.com/path/foo-bar", False),
    # '*' and '$' in the rule are still the special characters
    ("/path/*.html", "https://www.example.com/path/file-with-a-*.html", True),
    ("/path/*.html", "https://www.example.com/path/x.html", True),
    ("/path/foo$", "https://www.example.com/path/foo", True),
    ("/path/foo$", "https://www.example.com/path/foo-bar", False),
    ("/path/foo-$", "https://www.example.com/path/foo-$", False),  # '$' anchors: the URI's '$' is data
    ("/path/a$b", "https://www.example.com/path/a$b", True),  # a non-final '$' is a literal
    # reserved escapes in the path stay distinct from the character (RFC: not decoded)
    ("/a%2Fb", "https://example.com/a%2fb", True),
    ("/a/b", "https://example.com/a%2Fb", False),
    # query structure regression: ?, =, & and ; keep their meaning
    ("/list?a=b&c=d", "https://example.com/list?a=b&c=d", True),
    ("/list?a=b&c=d", "https://example.com/list?a=b&c=d&e=f", True),
    ("/list?a=b&c=d", "https://example.com/list?a=b&c=x", False),
    ("/list?a=b&c=d", "https://example.com/list?c=d&a=b", False),  # parameter order is significant
    ("/list?a=b;c=d", "https://example.com/list?a=b;c=d", True),
    ("/*?sessionid=", "https://example.com/page?sessionid=9", True),
    ("/*?sessionid=", "https://example.com/page?x=1&sessionid=9", False),
    ("/*sessionid=", "https://example.com/page?x=1&sessionid=9", True),
    # documented consequence of the query interpretation: a '/' inside a query value is data
    ("/*/x", "https://example.com/a?next=/x", False),
]


@pytest.mark.parametrize("kind", ["disallow", "allow"])
@pytest.mark.parametrize(("rule", "url", "matches"), RFC_CASES)
def test_rfc9309_percent_encoding_and_special_characters(rule: str, url: str, matches: bool, kind: str) -> None:
    fetchable = decision(rule, kind, url)
    if kind == "disallow":
        assert fetchable is (not matches)
    else:
        assert fetchable is matches


@pytest.mark.parametrize(
    ("text", "rule", "expected"),
    [
        ("/foo/bar/%62%61%7A", True, "/foo/bar/baz"),
        ("/foo/bar/ツ", True, "/foo/bar/%E3%83%84"),
        ("/foo/bar?baz=https://foo.bar", True, "/foo/bar?baz=https%3A%2F%2Ffoo.bar"),
        ("/foo/bar?baz=https://foo.bar", False, "/foo/bar?baz=https%3A%2F%2Ffoo.bar"),
        ("/a?x=1&y=2;z=3", False, "/a?x=1&y=2;z=3"),
        ("/q?a=b?c@d[e]", False, "/q?a=b%3Fc%40d%5Be%5D"),
        ("/p/*.html$", True, "/p/*.html$"),
        ("/p/*$x", True, "/p/*%24x"),
        ("/p/*.html", False, "/p/%2A.html"),
        ("/p/foo-$", False, "/p/foo-%24"),
        ("/p/%2a/%24", True, "/p/%2A/%24"),
    ],
)
def test_canonical_robots_path(text: str, rule: bool, expected: str) -> None:
    from agentic_seo.web.robots import canonical_robots_path

    assert canonical_robots_path(text, rule=rule) == expected
