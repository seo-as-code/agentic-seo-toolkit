---
STATUS: DRAFT
TYPE: PRODUCT_VISION
IMPLEMENTATION: NOT AUTHORIZED (this document does not authorize implementation)
AUTHORITY: product guidance; specifications and ADRs remain the technical authority
LAST_REVIEWED: 2026-10-08
---

# Product Vision — Agentic SEO Toolkit

> English translation of [`PRODUCT_VISION.md`](PRODUCT_VISION.md). The Spanish version is the reference; if they differ,
> the Spanish one prevails.

> **Status: DRAFT.** The project's North Star. It guides future specifications; it does not replace them, does not
> replace or modify any ADR, does not authorize implementation and does not reopen accepted decisions
> (§16 *Relationship with current architecture*).

## 0. How to read this document

Every relevant statement carries a label:

| Label | Meaning |
|---|---|
| **[DECIDED + ADR]** | Already accepted decision, backed by an ADR or by a recorded owner decision. This document only reflects it. |
| **[DIRECTION]** | Product direction accepted conceptually, still without a technical specification. It is not an architecture decision. |
| **[OPEN]** | Pending decision. It must not be treated as implicitly resolved. |

A DIRECTION only becomes a technical decision through the SDD cycle (SPECIFY → VERIFY → DECIDE → AUTHORIZE). If this
document and an ADR disagree, the ADR prevails.

## 1. Mission

Build a professional audit and intelligence platform that turns a domain and its project context into a traceable,
prioritized and verifiable SEO, GEO and AI-visibility analysis, backed by the best available evidence.

The goal is **not** a crawler or an isolated GEO tool, but a system that relates evidence from several sources and
perspectives without losing its provenance.

## 2. North Star

> Build a professional SEO, GEO and AI-visibility audit and intelligence platform that lets you enter a domain/URL,
> connect owned and external sources, acquire and normalize evidence, run deterministic and experimental analysis,
> measure visibility in search engines and AI systems, diagnose problems, estimate business impact, generate
> actionable recommendations and, progressively, execute actions through observable and evaluable agents.

Control question for any future development: **does this bring the system closer to this product without breaking
traceability or the deterministic core?**

## 3. Conceptual model: URL/domain + Project Context

**[DIRECTION]** The product's input is not "a URL". It is:

```text
URL / domain  +  Project Context  →  Audit / Intelligence System
```

A URL is enough for part of the technical analysis. Other analyses need context the URL does not contain:

| Context | Needed by, for example |
|---|---|
| brand and entities | AI Visibility, Local & Entity |
| declared competitors | Search Intelligence, AI Visibility (ADR-031) |
| markets, countries and languages | Search Intelligence, AI Visibility |
| connected accounts and credentials | Search Performance (GSC, GA4), Local (GBP) |
| keyword or prompt sets | Search Intelligence, AI Visibility |
| datasets or exports | `import_export` sources |

With the available context, the system must produce the subset of analysis that context allows, and declare what it
could not analyse and why. It must never present an analysis with missing sources as complete.

## 4. Product flow

```text
URL/domain + project context
→ acquisition → normalization → evidence / provenance
→ analysis → metrics / rules → findings
→ diagnosis ‖ business impact
→ recommendations / action plan
→ report / dashboard / API
→ remeasurement (new Run)
```

And, progressively: observable and evaluable agents, and execution of actions with validation (§11).

## 5. Principles

| # | Principle | Status |
|---|---|---|
| A | **Deterministic core first.** Acquisition, normalization, metrics and rules are deterministic. Deterministic workflows are the core; the agentic layer builds on them and on existing capabilities later. LLMs do not replace sufficient deterministic rules. | [DECIDED + ADR] ADR-002, ADR-006 |
| A.1 | **LangGraph is not the domain architecture.** Models know no orchestrator and `WorkflowState` is plain JSON; LangGraph will be an orchestration / agentic execution layer when the time comes. | [DECIDED + ADR] ADR-003, ADR-004; AGENTS.md §18 |
| B | **Shared evidence, separate domains.** Domains share acquisition, normalization, provenance and evidence infrastructure, but keep their own models, metrics, rules, analysis, findings and diagnoses. There is no single analytical model. | [DECIDED] GSC/GEO separation (owner decision, 2026-09-30, `ROADMAP.md`); ADR-029 (general `Observation`). Separation mechanism: ADR-043 (PROPOSED) |
| C | **Explicit Run.** Analysis is executed inside a Run, distinct from acquisition. The Run allows running analysis, keeping history, comparing executions, re-measuring and linking every result to a concrete execution. | [DECIDED + ADR] ADR-025, ADR-026. Run inputs and executor: ADR-042 (PROPOSED) |
| D | **Explicit metrics and rules.** Between analysis and findings there is an explicit layer of metrics, rules and interpretation. A finding is never an implicit result of analysis. | [DECIDED + ADR] ADR-002, ADR-017 |
| E | **Business Impact as its own capability**, in parallel to Diagnosis (§9). | [DIRECTION] |
| F | **Remeasurement.** `Recommendation → ValidationPlan → new Run → Outcome`. A recommendation is not the end of the system. | [DECIDED + ADR] ADR-011 (contract); the product capability is [DIRECTION] |
| G | **Evaluation before critical LLMs.** No interpretive LLM component is added without an explicit evaluation harness. Using an LLM is not the same as having a reliable system. | [DECIDED] sequencing principle in `ROADMAP.md`; ADR-013 (an LLM's self-declared confidence does not count) |
| H | **LangSmith, cross-cutting only.** It may be used for tracing, observability and evaluation; never as the source of truth. Truth lives in the system's models (`LLMCall`, provenance, recorded decisions). | [DIRECTION]; consistent with ADR-005 (traceability is models, not logs) |
| I | **Mandatory provenance.** Every result traces back to the acquired raw data. | [DECIDED + ADR] ADR-005, ADR-026, ADR-033 |
| J | **No structural dependency on a provider.** Sources come in through the catalogue and the collector contract; no specific provider is a requirement of the core. | [DECIDED + ADR] ADR-027, ADR-040 |

## 6. Product domains

**[DIRECTION]** Five main domains. All of them use the common infrastructure (§8) and none shares domain models with
another. What follows describes their scope, not their specification.

### 6.1 Technical & On-page SEO

- **Problem:** whether the site is crawlable, indexable, renderable, fast and understandable for search engines and AI
  systems.
- **Evidence:** what the server returns to a crawler (`crawl_observation`), field and lab data (`field`, `lab`),
  structured-data validation (`validation`).
- **Sources:** native crawler [DECIDED + ADR] ADR-035/036; Screaming Frog (parked, [DECIDED] owner decision
  2026-09-30); CrUX; PageSpeed / Lighthouse.
- **Analysis:** crawlability, indexability, rendering, content, internal linking, structured data, performance.

### 6.2 Search Performance

- **Problem:** how the site performs in the search engine: impressions, clicks, CTR, queries, landing pages.
- **Evidence:** metrics the search engine reports about the site itself (`search_reported`) and behaviour measured on
  the site (`analytics`).
- **Sources:** Google Search Console; GA4 where relevant.
- **Analysis:** performance per query and page, evolution across Runs, relation between search and business.
- **Current constraint:** [DECIDED + ADR] production catalogues contain no `search.*` capabilities or properties; the
  Phase 0 search slice moves to a test domain (`fixture.*`) in `tests/`; `SearchPerformance` is kept for the future
  GSC domain; `SEARCH.CTR_BELOW_EXPECTED` leaves the production catalogue when the rule leaves `src` (ADR-040 D-A12,
  decision 7, alternative C; SPEC-PIPE-001 §10; the removal happens in SPEC-PIPE-002 M3). This document does not
  reopen that decision.

### 6.3 Search Intelligence

- **Problem:** the search environment in which the entity competes, not just the internal state of the site.
- **Scope:** SERPs, rankings, keywords, search landscape, competitors, SERP features, search opportunities,
  geographical and linguistic context, and history when available.
- **Evidence:** SERP observations from a concrete vantage point (`serp_observation`) and third-party estimates
  (`third_party_estimate`). They are different measurement kinds and are not mixed (COLLECTOR_ARCHITECTURE §7).
- **Model already decided:** [DECIDED + ADR] `SearchQuery`, `QuerySet`, `SERP`, `SERPResult` and SERP features as
  catalogue types (ADR-030); declared vs observed competitors, without automatic classification (ADR-031).
- **Analysis:** search landscape, presence and positions against competitors, features that capture the SERP,
  opportunities and their context.

**DataForSEO — strategic provider.** [DIRECTION] DataForSEO is the strategic and priority source for this domain. It
can provide a fundamental part of the evidence needed to observe search results, analyse rankings, study keywords and
competitors, study SERP features, build the search landscape and put SEO opportunities and problems in context. Two
points of rigour:

- DataForSEO delivers both observations (SERP API → `serp_observation`) and estimates (Labs: ranked keywords,
  estimated traffic, competitors → `third_party_estimate`). The product must keep that distinction all the way to the
  report.
- DataForSEO is an **evidence provider inside the domain**, not an architectural dependency of the system:

```text
Correct                                   Incorrect
Search Intelligence                       Agentic SEO Toolkit
├── DataForSEO                            └── DataForSEO
├── other Search Intelligence sources
└── future sources
```

It comes in as one more Source in the catalogue, with its capabilities and its collector (ADR-027, ADR-040). Adding
equivalent or complementary sources remains open ([OPEN] §14.8).

### 6.4 AI Visibility / GEO

- **Problem:** how a brand or entity appears in the answers of AI systems.
- **Scope:** brand and entity mentions, citations and cited URLs, visibility, share of voice, comparison across models
  and providers, per-prompt observations.
- **Evidence:** answers of an AI system to a prompt (`ai_answer`, COLLECTOR_ARCHITECTURE §7).
- **Sources:** AI providers and models, versioned prompt sets.
- **Direction:** [DIRECTION] queries to AI systems are **acquisition**: the provider is a Source, each query belongs to
  a Collection and the answer is kept as a RawArtifact (prompt, provider, model, configuration, timestamp, answer,
  citations). Metrics are computed later, in the analysis. Sampling and reproducibility are part of the domain's
  methodology.
- **Open:** how acquisition is implemented for each provider (§7.2) and the semantics of the LLM as an object of
  measurement (§7.1). The nature of `AIVisibilityObservation` remains open (`ROADMAP.md`).

### 6.5 Local & Entity

- **Problem:** local presence and consistency of the entity's information.
- **Scope:** Google Business Profile listings, NAP and entity consistency, local presence, entity information.
- **Evidence:** state of listings and directories (`listing_observation`); listing performance metrics
  (`search_reported`).
- **Sources:** GBP, Uberall, other local sources.

### 6.6 Search Intelligence as context for diagnosis

**[DIRECTION]** The product does not diagnose SEO by looking only at the site. It combines perspectives:

| Perspective | Example sources |
|---|---|
| 1. Owned system | crawler, GSC, GA4, CrUX |
| 2. Search environment | DataForSEO, SERPs, keywords, rankings, competitors |
| 3. AI environment | AI providers, prompts, answers, citations, visibility |
| 4. Local / entity environment | GBP, Uberall, entity data |
| 5. Business impact | observed and derived metrics; estimates where appropriate |

These perspectives are related through evidence and provenance, without merging into a single domain model. Any
cross-domain analysis must be declared explicitly as such; its mechanism is not specified.

## 7. AI / LLM semantics — open questions

### 7.1 LLM as interpreter vs LLM as object of measurement — [OPEN]

There are two distinct roles:

- **A. LLM as an instrument** of interpretation or generation (for example, drafting a diagnosis).
- **B. AI system as the object of measurement**: in AI Visibility, the generated answer is precisely the observed
  phenomenon.

ADR-014 states that an LLM does not produce evidence, which fits role A. Role B creates a tension with that wording that
must be resolved later, in the appropriate decision process. This document does not resolve it or modify ADR-014.

### 7.2 Acquisition from AI providers — [OPEN]

AI providers will need acquisition mechanisms, and the current architecture rules restrict certain SDKs and imports in
certain layers (`ARCHITECTURE.md` §3; ADR-010, ADR-024). It remains open whether REST/HTTP, SDKs, architectural
exceptions or a specific layer will be used. Current rules do not change because of this document.

## 8. Conceptual architecture

```text
                    PROJECT
                       │
             URL / DOMAIN + CONTEXT
                       │
                       ▼
                 ┌───────────┐
                 │    RUN    │◄──────────────────────────────┐
                 └─────┬─────┘                               │
                       ▼                                     │
             ┌───────────────────┐                           │
             │  Deterministic    │                           │
             │  Workflows        │                           │
             └─────────┬─────────┘                           │
                       ▼                                     │
                  ACQUISITION                                │
                       │                                     │
     ┌─────────────┬───┴──────────┬──────────────┐           │
     │             │              │              │           │
  Website /    First-party     Search           AI          │
  Crawlers     APIs            Intelligence   Providers     │
  (crawler,    (GSC, GA4,      (DataForSEO,   (prompts,     │
   SF…)        CrUX, PSI,      SERPs, other)   models)      │
               GBP…)                                         │
     └─────────────┴───────┬──────┴──────────────┘           │
                           ▼                                 │
                     RAW ARTIFACTS                           │
                           ▼                                 │
                     NORMALIZATION                           │
                           ▼                                 │
                 EVIDENCE / PROVENANCE                       │
                           │                                 │
     ┌──────────┬──────────┼───────────┬────────────┐        │
     ▼          ▼          ▼           ▼            ▼        │
 Technical   Search     Search        AI         Local &     │
 & On-page   Perform.   Intel.     Visibility    Entity      │
     └──────────┴──────────┼───────────┴────────────┘        │
                           ▼                                 │
                    METRICS / RULES                          │
                           ▼                                 │
                       FINDINGS                              │
                           │                                 │
                  ┌────────┴────────┐                        │
                  ▼                 ▼                        │
              DIAGNOSIS      BUSINESS IMPACT                 │
                  └────────┬────────┘                        │
                           ▼                                 │
                    RECOMMENDATIONS                          │
                           ▼                                 │
                      ACTION PLAN                            │
                           ▼                                 │
               REPORT / DASHBOARD / API                      │
                           ▼                                 │
                     REMEASUREMENT ──────── NEW RUN ─────────┘

  ┌──────────────────────────────────────────────────────────────┐
  │ Agentic Layer (future): LangGraph                            │
  │ Orchestrates existing workflows and capabilities; no swap    │
  └──────────────────────────────────────────────────────────────┘
  Cross-cutting: Evaluation harness · Observability (LangSmith, not source of truth)
                 · Credentials and confidentiality · Cost
```

- **[DECIDED + ADR]** `Source → Collection → RawArtifact → Normalization` and the separation of the Run (ADR-025,
  ADR-033, ADR-034, ADR-040, ADR-041).
- **[DIRECTION]** Five analysis domains, Business Impact in parallel to Diagnosis, remeasurement loop as a product
  capability, cross-cutting layers.
- **[DIRECTION]** The agentic layer is a future upper layer. It operates on existing deterministic workflows and
  capabilities; it does not write evidence or replace the core. Its concrete limits will be specified when it is
  addressed.

## 9. Evidence, provenance and epistemic status

**[DECIDED + ADR]** For every result, the system preserves:

- source (Source) and acquisition (Collection, RawArtifact with its hash);
- normalization (normalizer, version, `NormalizationOutcome`);
- version of catalogues and components;
- temporal context (when it was acquired and for which period);
- relation between raw data and normalized objects;
- traceability up to observations, findings and recommendations.

(ADR-005, ADR-026, ADR-033, ADR-034, ADR-039, ADR-041.) The nature of the evidence (`EvidenceNature`) and its origin
(`ProducerType`) are separate axes (ADR-014); the semantics of `confidence` is fixed in ADR-013.

**[DIRECTION] Epistemic status of product statements**, as an axis separate from `EvidenceNature`:

| Status | Meaning |
|---|---|
| OBSERVED | measured directly by a source |
| DERIVED | computed deterministically from observed data |
| ESTIMATED | computed with explicit assumptions or taken from a third-party model |
| INFERRED | interpretive conclusion drawn from evidence |

An estimate is never presented as an observation. Its technical form (where the axis lives and how it relates to
`EvidenceNature`, `measurement_kind` and `confidence`) is not specified yet.

### Business Impact

**[DIRECTION]** Its own capability, in parallel to Diagnosis:

- it consumes observations, derived metrics, findings and diagnoses;
- it feeds prioritization, recommendations and the action plan;
- with GSC and GA4 it can produce OBSERVED or DERIVED impact; without them only ESTIMATED, with explicit assumptions;
- it never automatically mixes estimated impact with observed evidence.

## 10. Product outputs

**[DIRECTION]** Main outputs: audit results, findings, diagnosis, business impact, recommendations, action plans,
reports, dashboard, Run history, comparisons across Runs, remeasurement and API.

The product surface evolves without redesigning the data core:

```text
CLI / report  →  projects and history  →  API / dashboard  →  full web platform
```

This is possible because the core already separates contracts, storage and presentation (ADR-012, ADR-020, ADR-023:
the report is a manifest of references resolved by a `ReportAssembler`). If the evolution requires storage changes,
they are reviewed through an ADR (ADR-032, columnar storage, remains deferred).

## 11. Agentic evolution

**[DIRECTION]** Direction of product evolution, not a closed technical roadmap:

| Phase | Content |
|---|---|
| 1 | Deterministic workflows |
| 2 | Analysis + rules + findings + reports |
| 3 | Multi-source intelligence |
| 4 | Evaluation harness |
| 5 | LLM-assisted interpretation, evaluated |
| 6 | Agentic orchestration with LangGraph |
| 7 | Execution of actions + validation + remeasurement |

Each step builds on the previous one. An agent only comes in where it beats a fixed workflow, measured with the
harness ([DECIDED] sequencing principle in `ROADMAP.md`). An agent's decisions must be recorded and traceable. The
level of action automation is [OPEN] (§14.5).

## 12. Roadmap by vertical slices

**[DIRECTION]** Product direction, **not** an implementation authorization. Each slice goes through its own SDD cycle.

| Slice | Content |
|---|---|
| 0 — Foundations | SPEC-PIPE-001 (implementation authorized, in progress), SPEC-PIPE-002, Run, minimal rule engine and report |
| 1 | URL / crawl → normalization → Technical SEO → findings → recommendations → report |
| 2 | Search Intelligence with DataForSEO and, later, other Search Intelligence sources |
| 3 | GSC / GA4 / CrUX / PSI + Run history + business impact |
| 4 | AI Visibility / GEO and Local & Entity, according to later decisions |
| Before critical LLMs | Evaluation harness |
| Then | LLM-assisted diagnosis |
| Finally | Agentic layer (LangGraph / LangSmith) |

- DataForSEO does not become a dependency of the core: slice 2 adds a Source and its domain; it does not change the
  core.
- The order after slice 0 is [OPEN] (§14.2). The current sequence in `ROADMAP.md` (generic infrastructure → crawler
  vertical slice → GSC → GEO) is not modified by this document.

## 13. Out of scope / non-goals

The product does **not** aim, at least initially, to:

- reverse-engineer ChatGPT, Gemini, Perplexity or other AI systems;
- turn LangGraph into the central domain;
- use LLMs to replace deterministic rules when it is not necessary;
- treat all sources as a single semantic model;
- assume that a URL provides all the necessary information;
- present hypotheses as observations, or estimates as facts;
- turn a metric into a finding without explicit rules or interpretation;
- structurally couple the product to a single provider, such as DataForSEO.

## 14. Open product decisions

All **[OPEN]**. This document does not resolve them.

1. Consultant platform vs SaaS-first.
2. Final order of the verticals after slice 0.
3. Exact architecture of acquisition from AI providers (§7.2).
4. Formal treatment of the LLM as object of measurement vs interpreter (§7.1).
5. Level of action automation.
6. Commercial model and packaging.
7. JavaScript rendering.
8. Exact scope of Search Intelligence and how DataForSEO is combined with other sources.

## 15. Governance of this document

- It reflects [DECIDED + ADR] decisions; it does not create or modify them.
- A [DIRECTION] is not an architecture decision: it only becomes one through a specification and an ADR.
- An [OPEN] item is not resolved implicitly by appearing in a diagram or a slice.
- It does not reopen accepted decisions (ADR-001…ADR-041, separation of Source / Collection / RawArtifact / Run,
  deterministic core, traceable evidence, SDD cycle with VERIFY → DECIDE → AUTHORIZE, ban on resolving open decisions
  with speculative abstractions).
- It is updated when a product decision changes, not when a technical detail changes.

## 16. Relationship with current architecture

`PRODUCT_VISION.md`:

- **guides** development and serves as a criterion to prioritize specifications;
- **does not replace** the specifications (`docs/specifications/`);
- **does not replace** the ADRs (`docs/DECISIONS.md`);
- **does not authorize** implementation (`PROJECT_STATE.md` records the current gate);
- **does not modify** technical contracts or architecture rules (`ARCHITECTURE.md`, import-linter);
- **does not redefine** accepted decisions.

Specifications and ADRs remain the authority for technical decisions. `ROADMAP.md` remains the current technical
sequence; any change of order derived from this vision is decided and recorded there through the usual process.
