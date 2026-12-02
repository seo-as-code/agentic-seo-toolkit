# Roadmap

> **Naming note (December 2026):** "GEO Gauntlet" was published as [ai-visibility-benchmark](https://github.com/seo-as-code/ai-visibility-benchmark) and "AI Search Diagnostic Lab" as [glassbox-ai-search](https://github.com/seo-as-code/glassbox-ai-search). This document keeps the original names because it is a historical record.

> English translation of [`ROADMAP.md`](ROADMAP.md). The Spanish version is the reference; if they differ, the
> Spanish one prevails.

```text
PHASE 0  Architecture, Contracts & Vertical Slice         (closed, commit 5ac51c9)
   ↓
PHASE 1A Data Sources, Search Intelligence & Collector Architecture (design)  (closed)
   ↓
PHASE 1B Acquisition: 1B.1, 1B.2 and 1B.3a (closed); 1B.3b Screaming Frog parked
         ← next: shared generic infrastructure (SPEC-PIPE-001 + SPEC-PIPE-002, being specified)
   ↓
PHASE 2  Normalization & Analysis (columnar storage: ADR-032 deferred)
   ↓
PHASE 3  SEO/GEO Rule Engine (+ complete findings catalogue)
   ↓
PHASE 4  Evaluation Harness (gold sets, evals of rules and LLM interpretation)
   ↓
PHASE 5  Diagnosis Engine (LLM interpreters, evaluated against Phase 4)
   ↓
PHASE 6  Recommendation Engine (+ prioritization + re-measurement cycle)
   ↓
PHASE 7  Agentic Orchestration (only where it beats a deterministic workflow)
   ↓
PHASE 8  Observability & Enterprise Audit System
```

## Sequencing principles

- **Evaluation comes before LLM interpretation**: no `Interpreter` is added without a harness that measures its quality
  against a gold set.
- **Entry criterion for Phase 7:** an agent is only introduced for decisions that a fixed workflow does not handle well,
  measured against the Phase 4 harness.
- **No-duplication rule:** before every new capability, check `REUSE_INVENTORY.md` (search → evaluate →
  adapter/refactor → only then new code).

## Phase 1A (closed)

Deliverables: `SOURCE_INVENTORY.md`, `SOURCE_CAPABILITY_MATRIX.md`, `COLLECTOR_ARCHITECTURE.md`, `REUSE_PLAN.md`,
`SEARCH_INTELLIGENCE.md`, `COMPETITOR_MODEL.md`; review in `PHASE1A_REVIEW.md` (historical record); final state in
`PHASE1A_REPORT.md`.

- Decisions: ADR-025 to ADR-031 accepted and ADR-032 (columnar storage) deferred (`DECISIONS.md`).
- No production code, no external connections.
- Clarifications C-1 and C-2 **closed** in ADR-033 (Source = persisted provider; raw in
  `collections/<collection_id>/raw/`).

## Approved source priorities (Phase 1B)

- **P0:** Website/HTTP · native lightweight crawler · Google Search Console · Google Analytics 4 · Screaming Frog · CrUX.
- **P1:** PageSpeed Insights · Lighthouse · URL Inspection · DataForSEO/SERP · Web Search · JetOctopus · Google Business
  Profile · Uberall.
- **P2:** other sources added later (GEO Gauntlet run log, market log, Rich Results, LLM providers…).

No external credential is currently required: everything is validated first with fixtures, exports or test data, and
real credentials arrive later through integration tests.

## Development sequence (after parking Screaming Frog)

Decided by the owner on 2026-09-30. It replaces the source order of the Phase 1B list as the critical path.

1. **Shared generic infrastructure**, designed and stabilized before any new source:
   `Source → Collection → RawArtifact → Normalizer → NormalizationOutcome → Run → Analyzer → Observation`.
   It is specified jointly in two documents:
   - [`specifications/PIPELINE_ACQUISITION_NORMALIZATION.md`](specifications/PIPELINE_ACQUISITION_NORMALIZATION.md)
     (SPEC-PIPE-001: catalogues, collector and normalization contracts, `NormalizationOutcome`, `mapping_unverified`;
     includes 1B.4 and the implementation of ADR-039);
   - [`specifications/ANALYSIS_ENTRY.md`](specifications/ANALYSIS_ENTRY.md) (SPEC-PIPE-002: Run inputs, `Analyzer`,
     `Observation`, `DataAvailability`; closes OI-003).

   It is implemented in layers: SPEC-PIPE-001 first, then SPEC-PIPE-002.
2. **Validation of the architecture with the native-crawler vertical slice**, without new sources.
3. **Search/SEO domain (GSC):** import, normalization, `SearchPerformance`, Search/SEO analysis and findings. Until this
   phase, GSC is only a conceptual reference case to validate the generic import contract (SPEC-PIPE-001 §10); it is
   not implemented.
4. **AI Visibility domain (GEO):** import, normalization, AI-visibility observations, metrics and findings. An
   independent, later phase; **not brought forward** (P2 priority unchanged). The nature of `AIVisibilityObservation`
   remains open: it will be decided after the general `Observation` contract and the analysis of the GEO domain.

Separation rules:

- GSC and GEO are **independent domains**. They reuse the generic acquisition, normalization and analysis
  infrastructure, but **share no** domain models, metrics or analysis logic.
- They are not implemented at the same time by default. Being plannable in parallel does not mean they are mixed.
- Screaming Frog remains parked (1B.3b) and is not part of this sequence.

## Phase 1B

```text
1B.1  Collection / RawArtifact / Acquisition Infrastructure   (closed, ADR-034)
      ├── 1B.1.1 Collection / RawArtifact
      ├── 1B.1.2 Acquisition lifecycle
      └── 1B.1.3 Storage + idempotency
1B.2  Website / HTTP + Native Crawler                          (closed, ADR-035; acquisition only)
1B.3a Crawl Normalization                                      (closed, ADR-036, ADR-037)
1B.3b Screaming Frog                                           (parked: off the critical path; specification BLOCKED)
1B.4  Source / Capability Catalog + Collector Contracts
1B.5  GSC
1B.6  GA4
1B.7  CrUX
…     remaining sources according to the approved priorities
```

**1B.1 (closed):** `Collection` with lifecycle (`requested → acquiring → complete | partial | failed`;
`not_attempted`), `CollectionAttempt` with `AcquisitionOutcome`, `request_fingerprint`, `raw_artifact_ids`;
`ingest_bytes`/`read_raw_bytes`; project isolation; recognition of repeated requests and content without merging;
append-only revisions (ADR-033, ADR-034).

**1B.2 (closed):** Source `native_crawler` (`http.page_fetch`, `crawl.page_inventory`, `crawl.robots`,
`crawl.sitemap`); real (stdlib) and fake `HttpTransport`; `AcquisitionRunner`; `CoverageReport`; robots RFC 9309; HTTP
envelope + body as raws; T-17 (no network in tests). No normalizers or crawl models.

**1B.3a — Crawl Normalization (closed):** D-1 decided (ADR-036): `CrawlResource` + `HttpResponseFacts` +
`document_status` + `unavailable`, `HtmlDocument` + `Link`; `LinkEdge` only in analysis; `Page` replaced. Native
normalizer per exchange (envelope + body) with deterministic identity and `put_idempotent` (ADR-037).

**1B.3b — Screaming Frog (not started; specification BLOCKED; PARKED off the critical path).** Specification:
`specifications/SF_INTEGRATION.md` (SPEC-SF-001; Round 3 completed, decisions in ADR-036 amendment A2, ADR-038 and
ADR-039); evidence: `research/SCREAMING_FROG.md`. Structure of `Collection.import_metadata` (OD-1): specification
authorized (V2; ADR-038 A1), implementation not authorized. The architecture blockers are closed: recording the
rejection of an import (narrowed OD-9) and the "mapping not verified" state (OD-12) were decided in ADR-039. Still
pending evidence or confirmation (§30 of the specification): V1 (non-2xx rows, B-4), V-n (empty text vs absent, B-5)
and confirmation of the column table and D-1f (OD-7, B-6). **No Screaming Frog implementation is authorized**, no
other Toolkit work depends on this integration, and nothing new may require Screaming Frog data while it remains
parked. The scope of link exports (D-1c) does not block if they are excluded from the first integration. Coverage
Analysis (comparing Collections with sitemap, GSC, SF) is a future ANALYSIS capability.

**ADR-039 (accepted, not implemented; generic for all sources):** minimal `NormalizationOutcome` per (Collection,
normalizer, version) and a `mapping_unverified` level in `Unavailability`. Its implementation, when authorized, starts
with the native crawler normalizer and does not reactivate 1B.3b.

**Pending, outside 1B.1:** `DataAvailability` (with `Observation`), `duplicate_of`, deferred `Collection` fields
(`mode`, `source_version`, `import_metadata`…), `Run.consumed_collection_ids` (with the analysis infrastructure),
source and capability catalogues (1B.4), fixture/mock transport and collector contract tests.

OI-001 and OI-002 were closed in Phase 0 (ADR-023, ADR-024). OI-003: design closed (ADR-026, alternative A),
partially implemented (ADR-033, ADR-034; `Run.consumed_collection_ids` missing).

Do not implement future phases without their own approved specification.

> **Note on currency:** this roadmap text predates SPEC-PIPE-001 layer L0, which has since been implemented (it adds
> `Collection.mode`, `import_metadata` and `NormalizationOutcome`). The current state is in
> [`PROJECT_STATE.md`](../PROJECT_STATE.md).
