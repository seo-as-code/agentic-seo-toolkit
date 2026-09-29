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

## Screaming Frog Integration

STATUS: UNDER_REVIEW / BLOCKED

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

STATUS: REVIEWED

Implementation status:

IMPLEMENTATION: NOT AUTHORIZED

Current revised classification:

- NORMALIZED: 20
- RAW: 5
- ANALYSIS: 7
- TOOL-SPECIFIC: 15
- NOT NEEDED: 16

Total:

63 columns

The revised classification remains subject to the remaining verification and architecture gates.

---

# Screaming Frog — Current Decisions

## G1 — import_metadata

STATUS: RESOLVED — DESIGN

Activation:

BLOCKED UNTIL ARCHITECTURE DECISION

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

STATUS: BLOCKED

Problem:

The meaning of empty or missing fields can depend on Screaming Frog configuration.

Therefore:

empty ≠ necessarily absent

and:

unknown configuration ≠ feature disabled.

A configuration-unknown absence state is required.

Architecture decision / ADR amendment required.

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

---

## G4 — Headings

STATUS: OPEN

The Screaming Frog export contains fields such as:

- H1-1;
- H2-1;
- H2-2.

These represent first occurrences by level but do not necessarily provide complete document order.

The canonical model must not claim more ordering information than the source actually provides.

---

## G5 — Meta Robots

STATUS: CLASSIFICATION RESOLVED

Current classification:

- Meta Robots 1 → RAW until bot attribution and configuration are verified;
- X-Robots-Tag 1 → conditional NORMALIZED;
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

STATUS: CLASSIFICATION RESOLVED / SEMANTICS UNVERIFIED

`Size` remains:

RAW

Reason:

The available documentation and the observed relationship between `Size` and `Transferred` in the real 19.8 export are not currently consistent enough to assign canonical semantics.

Do not create a canonical `body_size` field from this value until verified.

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

IMPLEMENTATION: NOT AUTHORIZED

Current Screaming Frog integration must remain in analysis / verification / architecture work.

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

The current blocking items for the next Screaming Frog implementation step are:

1. Architecture decision for `import_metadata`;
2. ADR-036 amendment for configuration-unknown semantics;
3. ADR-036 clarification for heading semantics;
4. Verification of Screaming Frog 19.8:
   - Size semantics;
   - extraction defaults;
   - Status semantics;
   - Meta Robots format;
   - X-Robots-Tag format;
   - Meta Refresh format.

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

## Step 1

Review and approve the revised 63-column classification.

## Step 2

Review and approve the `import_metadata` design.

## Step 3

Create the required architecture decision(s).

## Step 4

Amend ADR-036 where required.

## Step 5

Perform the remaining Screaming Frog 19.8 verification.

## Step 6

Re-evaluate the implementation gate.

## Step 7

Only after authorization, proceed with the relevant implementation.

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

SCREAMING FROG INTEGRATION: UNDER_REVIEW / BLOCKED

IMPLEMENTATION: NOT AUTHORIZED

NEXT:

Architecture decisions
→ verification
→ implementation gate
→ authorized implementation