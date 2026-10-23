# Project State

## Project

Agentic SEO Toolkit

## Current Methodology

The project follows Specification-Driven Development (SDD).

Lifecycle:

DISCOVER
→ SPECIFY
→ VERIFY
→ DECIDE
→ AUTHORIZE
→ IMPLEMENT
→ TEST
→ VALIDATE
→ FREEZE / REVISE

The repository is the durable source of project state and decisions.
Conversation history is not authoritative when it conflicts with repository documentation.

## Repository Independence and Data Governance

The repository is a fully independent project. It was moved out of its former parent folder
(`parent-workspace/`) into a plain container folder that is not a git repository and holds no agent
instructions; the Python environment was recreated at the new location. No architecture, contract or
code changes were involved.

- The original Phase 0 specification is kept as a byte-identical historical record in
  `docs/history/FASE-0-agentic-seo-toolkit.md` (see `docs/history/README.md`).
- `docs/DATA_GOVERNANCE.md` is the single normative source for confidentiality and data handling;
  the toolkit no longer depends on another repository's rules (`AGENTS.md` §23).

---

# Current Phase Status

## Phase 0 — Foundation

STATUS: COMPLETE

Completed:

- domain architecture;
- base models;
- value objects;
- provenance;
- append-only revisions;
- storage;
- protocols;
- validation;
- project isolation;
- initial vertical slice;
- deterministic architecture foundations.

---

## Phase 1A — Source and Capability Architecture

STATUS: COMPLETE

Completed:

- Source / Capability distinction;
- Collection architecture;
- source inventory;
- source capability matrix;
- collector architecture;
- Search Intelligence;
- competitor model;
- acquisition architecture;
- source authority principles.

---

## Phase 1B.1 — Acquisition and Collection Lifecycle

STATUS: COMPLETE

Completed:

- Collection;
- CollectionAttempt;
- RawArtifact;
- acquisition lifecycle;
- request fingerprint;
- raw hashing;
- append-only revisions;
- project isolation;
- provenance;
- acquisition error handling.

---

## Phase 1B.2 — Native Crawler Acquisition

STATUS: COMPLETE

Completed:

- HTTP acquisition;
- HTTP transport abstraction;
- robots.txt acquisition;
- sitemap acquisition;
- crawl coverage;
- crawl limits;
- raw HTTP exchange;
- deterministic acquisition metadata;
- robots handling;
- transport failure handling.

---

## Phase 1B.3a — Crawl Normalization

STATUS: COMPLETE

Completed:

- CrawlResource;
- HtmlDocument;
- HTTP response facts;
- URL references;
- robots directives;
- headings;
- links;
- hreflang;
- canonical representation;
- normalization invariants;
- deterministic normalization;
- idempotent normalization.

---

# Current Work

## Screaming Frog Integration (Roadmap 1B.3b)

STATUS: BLOCKED

IMPLEMENTATION: NOT AUTHORIZED (no Screaming Frog implementation of any kind is authorized)

CRITICAL PATH: PARKED (2026-09-30) — the integration is out of the Toolkit critical path. It is blocked only by
empirical evidence (B-4, B-5) and a user confirmation (B-6); no other Toolkit work depends on it, and no new work may
require Screaming Frog data while it is parked. The architecture blockers B-2 and B-3 were closed by ADR-039.

Specification:

- `docs/specifications/SF_INTEGRATION.md` (SPEC-SF-001) — STATUS: BLOCKED

Evidence:

- `docs/research/SCREAMING_FROG.md` — dataset, documentation, capabilities, verifications and review history.

The specification and the evidence dossier are the durable record of the Screaming Frog review.
This file only summarizes their state.

Current objective:

Determine the correct semantic integration of Screaming Frog into the Agentic SEO Toolkit.

The objective is NOT to reproduce the Screaming Frog schema.

The objective is to determine:

- what evidence Screaming Frog provides;
- what that evidence means;
- who is authoritative for each concept;
- what can be normalized;
- what must remain RAW;
- what is ANALYSIS;
- what is TOOL-SPECIFIC;
- what is NOT NEEDED;
- what information is required for reproducibility.

Core principle:

> Source provides evidence; Toolkit defines semantics.

---

# Screaming Frog Review

## Round 1

STATUS: SUPERSEDED

The initial classification was reviewed and found to contain semantic problems.

---

## Round 2

STATUS: SUPERSEDED BY ROUND 3

Classification: 20 NORMALIZED / 5 RAW / 7 ANALYSIS / 15 TOOL-SPECIFIC / 16 NOT NEEDED.
Numeric corrections recorded when persisted: 17 columns are 100 % empty (not 12); Size/Transferred ratio
4.20–8.41 (median 4.73), not "~6.5".

---

## Round 3

STATUS: COMPLETED — PD-1 … PD-10 APPROVED by the user

IMPLEMENTATION: NOT AUTHORIZED

Formalized:

- ADR-036 amendment A2 (accepted, not implemented): `configuration_unknown` reason (PD-2); "mapping not verified"
  is a verification state, not absence — representation decided in ADR-039 (`mapping_unverified`); source-truncated lists are document-order
  prefixes (supports PD-1); 0..1 `HtmlDocument` confirmed for text-only, rendering needs a future ADR (PD-3);
- ADR-038 (principles accepted; structure accepted in amendment A1 — OD-1 V2 and coverage option A; not implemented):
  import context for `import_export` sources
  (PD-5) and Collection status ≠ crawl completeness, Coverage Analysis as a future capability (PD-6);
- ADR-039 (accepted, not implemented; generic, all sources): a minimal `NormalizationOutcome` per
  (Collection, normalizer, version) — `normalized` (object counts, zero allowed) or `rejected` (closed reason codes),
  written after the objects; an import rejection rejects the interpretation and leaves the Collection unchanged
  (closes OD-9 narrowed). Third `Unavailability` level `mapping_unverified` with an empty value (closes OD-12;
  amends the ADR-036 D-1e wording);
- PD-1 mapping, PD-4, PD-7, PD-8, PD-9, PD-10: decisions of the specification (§31).

`HtmlDocument.headings[]` is NORMALIZED: the canonical H1–H6 structure of the document. Screaming Frog
`H1-1` / `H2-1` / `H2-2` stay RAW, are not independent semantic or structural entities and are not mapped to
`headings[]` (ADR-036 A2.3). RAW does not mean "not useful".

Current classification (specification §12; changes approved via PD-1, PD-7, PD-8, PD-9; full table pending
confirmation OD-7):

- NORMALIZED: 9
- RAW: 16
- ANALYSIS: 7
- TOOL-SPECIFIC: 15
- NOT NEEDED: 16

Total:

63 columns

Changes vs Round 2:

- H1-1, H2-1, H2-2 → RAW, preserved; not mapped to `headings[]` (the export does not guarantee the complete,
  ordered heading sequence; PD-1, ADR-036 A2.3);
- X-Robots-Tag 1, Meta Refresh 1, Redirect URL, rel next/prev (HTML and HTTP), amphtml → RAW until semantics,
  extraction conditions and absence representation are verified (PD-9).

---

# Screaming Frog — Current Decisions

## G1 — import_metadata

STATUS: SPECIFICATION AUTHORIZED (OD-1 V2, specification §34; ADR-038 amendment A1) — IMPLEMENTATION NOT AUTHORIZED

Structure: generic envelope + source catalog; entry states known / unknown / not_applicable; basis declared /
artifact_verified (known ≠ verified). Values derivable from RAW are not declared (they go to
`TransformationStep.parameters`). `ui_language` = language of the Screaming Frog interface/export, derived by
identifying the export schema; it is NOT the language of the site/document and never feeds `HtmlDocument.html_lang`.
An import is rejected when its header set cannot be identified as a verified export schema. Coverage (option A):
`CoverageReport` = acquisition/ingestion coverage only; `truncation` stays in `import_metadata` and is not copied
to `known_gaps`; crawl completeness is future Coverage Analysis.

Mandatory field ≠ mandatory known value; `unknown` is explicit; omission invalidates the import; `unknown` ≠ `false`;
file name and operator notes are informative. Screaming Frog field list: specification §24.

The integration requires acquisition metadata capable of describing, where relevant:

- producer;
- producer version;
- export type;
- timezone;
- rendering mode;
- crawl mode;
- URL limits;
- extraction configuration;
- robots configuration;
- relevant crawl configuration.

The purpose is to prevent incorrect interpretation of otherwise ambiguous source data.

---

## G2 — Extraction Configuration

STATUS: DECIDED (ADR-036 A2.1, PD-2; not implemented) — "mapping not verified" representation DECIDED (ADR-039; not implemented)

Problem:

The meaning of empty or missing fields can depend on Screaming Frog configuration.

Therefore:

empty ≠ necessarily absent

and:

unknown configuration ≠ feature disabled.

Decision: `configuration_unknown` is a reason of `not_available` (not a new absence category).
"We have the RAW value but its canonical mapping is not verified" is a verification/mapping state, not absence;
its representation is the `Unavailability` level `mapping_unverified`, with an empty value (ADR-039; not implemented).

---

## G3 — Rendering

STATUS: CONCEPTUALLY RESOLVED / IMPLEMENTATION DEFERRED

Current architectural conclusion:

Rendering should be treated as an execution / transformation rather than simply as a property of a document.

Conceptually:

URL
→ HTTP exchange
→ raw representation
→ rendering execution
→ rendered representation
→ secondary observations

Potential future concepts include:

- rendering execution context;
- rendering configuration;
- rendering outcome;
- rendered representation;
- blocked resources;
- JavaScript errors;
- discovered resources.

No rendering implementation is currently authorized.

Decision (ADR-036 A2.4, PD-3): 0..1 `HtmlDocument` per resource is sufficient for a text-only import; no model
change now. In the future `raw_html` and `rendered_dom` must be distinguished and rendered representations linked to
their rendering execution/context (future ADR, OD-5).

---

## G4 — Headings

STATUS: DECIDED (PD-1 corrected; ADR-036 A2.3)

- `HtmlDocument.headings[]` is NORMALIZED and represents the canonical H1–H6 structure of the document
  (all headings, document order, level and text).
- Architectural goal: audit existence, count, order and hierarchy of H1–H6 over `headings[]` whenever a source
  provides sufficient information (today: the native crawler). Heading audits are a future ANALYSIS capability,
  not implemented.
- Screaming Frog `H1-1`, `H2-1`, `H2-2`, … stay RAW. They are partial projections of the export, not independent
  semantic or structural entities, and no heading audit is built on them.
- Internal → All is not mapped to `headings[]` (it does not guarantee the complete, ordered sequence); for that
  export `headings` is `not_supported`.

The canonical model must not claim more ordering information than the source actually provides.

---

## G5 — Meta Robots

STATUS: CLASSIFICATION RESOLVED

Current classification:

- Meta Robots 1 → RAW until bot attribution and configuration are verified;
- X-Robots-Tag 1 → RAW until verified (PD-9, approved; NORMALIZED candidate);
- Indexability → TOOL-SPECIFIC;
- Indexability Status → TOOL-SPECIFIC;
- own indexability interpretation → future ANALYSIS;
- Google indexing state → GSC.

Important distinction:

Screaming Frog Indexability
≠
Google indexing state.

---

## G6 — Links

STATUS: RESOLVED FOR INTERNAL EXPORT / OPEN FOR LINK EXPORTS

Current principle:

- individual link occurrences → NORMALIZED;
- aggregate link counts → ANALYSIS;
- Link Position → TOOL-SPECIFIC;
- complete LinkEdge remains an analysis structure unless future evidence requires persistence.

Link export integration remains open.

---

## G7 — Structured Data

STATUS: CONCEPTUALLY RESOLVED / DEFERRED

Future distinction:

- observed structured data → NORMALIZED;
- original structured-data markup → RAW;
- parser errors → ANALYSIS;
- Screaming Frog validation → TOOL-SPECIFIC;
- Google eligibility → Google authority.

No implementation currently authorized.

---

## G8 — Hreflang

STATUS: CONCEPTUALLY RESOLVED / DEFERRED

Current distinction:

- HTML hreflang declarations → NORMALIZED;
- HTTP hreflang declarations → NORMALIZED;
- sitemap hreflang → requires sitemap model;
- Screaming Frog hreflang validation → TOOL-SPECIFIC;
- reciprocity / clusters → ANALYSIS.

No implementation currently authorized.

---

## G9 — Version Drift

STATUS: POLICY RESOLVED

The current real dataset is from Screaming Frog 19.8.

Current documentation may describe later versions.

Therefore:

- mappings must be version-aware;
- current capabilities must not automatically be assumed to exist in 19.8;
- version and export schema must be considered when interpreting source data.

---

## G10 — Size

STATUS: DECIDED (PD-7) — RAW; `body_size` = `not_supported` for SF; exact semantics [VR]

`Size` remains:

RAW

Reason:

The available documentation and the observed relationship between `Size` and `Transferred` in the real 19.8 export are not currently consistent enough to assign canonical semantics.

Do not create a canonical `body_size` field from this value until verified.

Round 3: non-equivalence with `body_size` is established (the native field is the encoded body length; the
observed Size is not). Exact Size semantics remain [VR] (PD-7).

---

## G11 — HTML-First Acquisition

STATUS: OPEN HYPOTHESIS

Hypothesis:

Screaming Frog may be more valuable as a scalable evidence acquisition engine than as a provider of canonical metrics.

Potential model:

Screaming Frog
→ raw evidence
→ Toolkit normalization
→ Toolkit analysis

This remains a hypothesis.

It has NOT been promoted to an architectural principle.

---

# Current Evidence Classification

The project uses:

## RAW

Original source evidence preserved without assigning canonical semantics.

## NORMALIZED

Semantically stable evidence represented in the Toolkit's canonical model.

## ANALYSIS

Derived measurements or relationships calculated by the Toolkit.

## TOOL-SPECIFIC

Interpretations, proprietary metrics, heuristics or classifications belonging to the source/tool.

## NOT NEEDED

Data without a justified role in the current audit architecture.

RAW ≠ NOT NEEDED: RAW evidence is useful and preserved; only its canonical semantics is not yet demonstrated.

Core rule:

> One source column does not imply one canonical field.

---

# Source Authority Principles

The Toolkit must preserve source authority.

Examples:

GSC
→ Google Search performance and Google indexing information

GA4
→ analytics

CrUX
→ real-user field performance

Crawler / HTTP source
→ HTTP responses and fetched representations

Screaming Frog
→ observations and interpretations produced by Screaming Frog

Therefore:

Screaming Frog Indexability
≠
Google indexing state

and:

Screaming Frog GSC/GA4 integrations
≠
authoritative GSC/GA4 data.

The Toolkit should consume authoritative sources directly whenever they are available.

---

# Current Architecture Principle

The integration process is:

audit question
→ required evidence
→ source
→ collection
→ raw artifact
→ normalized data
→ analysis
→ finding
→ diagnosis
→ recommendation

The source schema must not define the canonical model.

The audit problem defines the required evidence.

---

# Current Implementation Gate

IMPLEMENTATION: AUTHORIZED only for SPEC-PIPE-001 (layers L0–L5, incremental gates; AUTHORIZE 2026-10-04).
Everything else: NOT AUTHORIZED.

Current Screaming Frog integration must remain in analysis / verification / architecture work.
No Screaming Frog implementation of any kind is authorized, and the integration is parked out of the critical path.

SPEC-PIPE-001 (generic acquisition and normalization contracts) is **VERIFIED** (DECIDE, 2026-10-04) and
**implementation is AUTHORIZED** (AUTHORIZE, 2026-10-04) under ADR-040 / ADR-041 (accepted), which also covers the
implementation of ADR-039 (`NormalizationOutcome`, `mapping_unverified`). Scope and gates:

- layers in order L0 (models) → L1 (catalogs) → L2 (collector) → L3 (contracts + normalization driver) → L4 (storage)
  → L5 (contract tests + test domain); each layer IMPLEMENT → TEST → VALIDATE before the next one starts; FREEZE at
  the end;
- per layer, report: what was implemented, files changed, tests run and results, regressions, validation against
  the specification, and whether the layer is VALIDATED;
- if a layer fails: STOP; classify as implementation defect / specification contradiction / missing contract /
  unresolved decision / test defect; a real contradiction with the specification or an accepted ADR requires a user
  decision before any architecture change;
- out of scope: SPEC-PIPE-002, ADR-042 / ADR-043, the OPEN FOR PIPE-002 points and every decision left open in
  SPEC-PIPE-001 §8 (no speculative abstractions to resolve them); no LLMs, agents or workflows; Phase 0 history unchanged.

Layer status: **L0 IMPLEMENTED and VALIDATED** (2026-10-22: models and enums; pytest 653 passed / 1 skipped, ruff,
mypy and import-linter green). L1–L5 not yet IMPLEMENTED.

SPEC-PIPE-002 is UNDER_REVIEW and ADR-042 / ADR-043 are PROPOSED: NOT AUTHORIZED.

Do NOT implement:

- Screaming Frog collector;
- Screaming Frog adapter;
- Screaming Frog normalizer;
- new Screaming Frog-specific canonical models;
- rendering implementation;
- structured-data implementation;
- sitemap hreflang implementation.

until the relevant specifications and architecture gates are authorized.

---

# Current Blocking Items

The current blocking items for the first Screaming Frog integration (Internal → All, text-only) are
(specification §30; aligned with `docs/ROADMAP.md`):

Architecture (structure not decided; must not be invented):

1. ~~B-1 — `import_metadata` structure (OD-1)~~ — specification AUTHORIZED (V2; ADR-038 A1); implementation not authorized;
2. ~~B-2 — OD-9 (narrowed): where/when an import rejection is recorded and the terminal Collection status~~ —
   RESOLVED in ADR-039 (`NormalizationOutcome`; the Collection is unchanged);
3. ~~B-3 — representation of "mapping not verified" (OD-12; ADR-036 A2.2)~~ — RESOLVED in ADR-039
   (`mapping_unverified`).

Empirical verification (SF 19.8, controlled site):

4. B-4 — non-2xx rows without document columns (V1, OD-8); not resolved by inference;
5. B-5 — empty vs absent text cells (V-n).

User confirmation:

6. B-6 — full §12.2 column table and ADR-036 D-1f (OD-7).

Decided in Round 3 (no longer blocking): headings (`headings[]` NORMALIZED; SF H1-1/H2-n RAW, not mapped), conditional fields (RAW until verified),
Size (RAW), Crawl Depth (ANALYSIS), `configuration_unknown` (decided, not implemented), 0..1 `HtmlDocument` for
text-only, non-2xx principles (PD-4), cross-source authority (PD-10).

Remaining 19.8 verifications that do not block the first integration because the affected columns stay RAW:
V-a (Size), V-b (extraction defaults), V-d (Status), V-e / V-f (directive formats), V5 / V6 (redirects, depth),
V7 (additional columns), V14 (truncation).

Open decisions (specification §26): OD-3, OD-5, OD-6, OD-7, OD-8, OD-10, OD-11
(OD-2 and OD-4 closed in Round 3; OD-1 specification authorized; OD-9 narrowed and OD-12 closed in ADR-039).

B-4, B-5 and B-6 remain pending evidence or confirmation. They block only SPEC-SF-001, which is parked out of the
critical path; they do not block the rest of the Toolkit.

Where verification cannot be obtained:

retain the affected evidence as RAW or explicitly non-authoritative.

Do not guess.

---

# Deferred Work

The following are not currently blocking the immediate text-only Internal → All integration:

- full rendering architecture;
- link exports without document context;
- structured-data model;
- sitemap model;
- sitemap hreflang;
- HTML-first acquisition decision;
- image-link alt semantics.

These remain future architecture/specification work.

---

# Immediate Next Actions

Development sequence (decided by the user, `docs/ROADMAP.md`): generic shared infrastructure →
native-crawler vertical slice → Search/SEO domain (GSC) → AI Visibility domain (GEO, independent and later; not
advanced). GSC and GEO are independent domains: they reuse the generic infrastructure but share no domain models,
metrics or analysis logic, and are not implemented together by default. The nature of `AIVisibilityObservation`
remains open.

## Step 1 (SPECIFY → VERIFY → DECIDE) — done for SPEC-PIPE-001

- `docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md` (SPEC-PIPE-001: 1B.4 + ADR-039 implementation):
  **VERIFIED** (2026-10-04) after three VERIFY rounds and the final §11 VERIFY (PASS). Governing decisions:
  ADR-040 and ADR-041, **ACCEPTED** (2026-10-04); their amendments to ADR-027, ADR-034, ADR-036 and ADR-039 are
  recorded as notes in `docs/DECISIONS.md` (not implemented).
- `docs/specifications/ANALYSIS_ENTRY.md` (SPEC-PIPE-002: analysis entry, closes OI-003): **UNDER_REVIEW**;
  ADR-042 / ADR-043 **PROPOSED**. It must align with SPEC-PIPE-001 (never the reverse); three points are recorded as
  OPEN FOR PIPE-002 (`MeasurementKind` duplicated in M0; A4.1 assumes `measurement_kind` per capability; `RuleContext`
  assumes an `absence_semantics` structure that is still open).

## Step 2

SPEC-PIPE-001 implementation **AUTHORIZED** (2026-10-04). L0 VALIDATED (2026-10-22). Next action: **IMPLEMENT L1**
(catalogs), then TEST and VALIDATE L1 before L2; continue layer by layer (L0–L5) → FREEZE. Then re-verify SPEC-PIPE-002 against the validated SPEC-PIPE-001, decide
ADR-042 / ADR-043, and only after its own authorization implement it (M0–M3).

## Step 3

Specify and build the native-crawler vertical slice (validation, no new sources).

## Screaming Frog (parked; reactivation only)

Not on the critical path. When reactivated:

1. produce Screaming Frog 19.8 verification exports on a controlled site, V1 and V-n first (specification §28) — B-4, B-5;
2. confirm the full §12.2 column table and ADR-036 D-1f (OD-7) — B-6;
3. confirm the reading of PD-4 for 301/302 (specification §31: "not automatically" = the 3xx status alone never
   creates a document; ADR-036 D-1j unchanged);
4. update the specification state (BLOCKED → VERIFIED only when §29.1 is met);
5. re-evaluate the implementation gate; implement only after explicit authorization.

---

# Do Not

Do not:

- implement before authorization;
- copy the Screaming Frog schema into the canonical model;
- treat Screaming Frog Indexability as Google indexing;
- infer unknown configuration;
- assume current Screaming Frog capabilities existed in version 19.8;
- treat rendering as a simple document property;
- promote HTML-first from hypothesis to principle without verification;
- introduce LLM agents prematurely;
- introduce LangGraph prematurely;
- introduce LangChain prematurely;
- modify architecture silently;
- commit implementation that has not passed its gate.

---

# Project State Rule

Update this file when a significant project state changes.

Update when:

- a phase is completed;
- a specification changes state;
- a blocker is resolved;
- a verification is completed;
- an architecture decision is approved;
- implementation becomes authorized;
- implementation is completed;
- validation succeeds.

Do NOT record normal conversation history.

This file describes the current state of the project, not the history of every discussion.

---

# Current State Summary

PHASE 0: COMPLETE

PHASE 1A: COMPLETE

PHASE 1B.1: COMPLETE

PHASE 1B.2: COMPLETE

PHASE 1B.3a: COMPLETE

SCREAMING FROG INTEGRATION: BLOCKED (SPEC-SF-001) and PARKED out of the critical path — Round 3 completed,
PD-1 … PD-10 approved, formalized in ADR-036 A2, ADR-038 and ADR-039; architecture blockers closed; pending
B-4, B-5 (evidence) and B-6 (confirmation)

ADR-039: ACCEPTED, NOT IMPLEMENTED

ADR-040, ADR-041: ACCEPTED (2026-10-04), implementation AUTHORIZED, NOT IMPLEMENTED

ADR-042, ADR-043: PROPOSED

IMPLEMENTATION: AUTHORIZED only for SPEC-PIPE-001 (L0–L5, incremental gates); everything else NOT AUTHORIZED

GENERIC INFRASTRUCTURE: SPEC-PIPE-001 — VERIFIED, implementation AUTHORIZED (2026-10-04), L0 VALIDATED (2026-10-22);
SPEC-PIPE-002 — UNDER_REVIEW

NEXT:

IMPLEMENT L1 → TEST → VALIDATE → … → L5 → FREEZE (SPEC-PIPE-001)
→ re-verify and decide SPEC-PIPE-002 / ADR-042–043 → SPEC-PIPE-002 (M0–M3)
→ native-crawler vertical slice
→ Search/SEO domain (GSC) → AI Visibility domain (GEO, later, independent)