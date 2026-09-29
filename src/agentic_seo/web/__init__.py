"""Pure, reusable web logic (ADR-035): URL normalisation, robots.txt (RFC 9309), link and
sitemap extraction, bounded content decoding.

No I/O, no network, no dependency on any other ``agentic_seo`` subpackage (import-linter).
Used by the native crawler to build its frontier and, later, by normalizers to re-derive the
same facts from the stored raw.
"""
