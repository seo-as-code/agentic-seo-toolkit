---
name: source-integration-protocol
description: Pre-implementation architecture gate for external data sources in the Agentic SEO Toolkit. Use BEFORE studying, integrating, importing or mapping any external tool, platform, API, provider, crawler, dataset, export (CSV, JSON, XML, NDJSON, HTML) or endpoint - e.g. Screaming Frog, Google Search Console, GA4, CrUX, PageSpeed Insights, Lighthouse, DataForSEO, JetOctopus, Uberall, Google Business Profile, Web Search, AI visibility providers - and before designing a collector, normalizer or adapter, comparing sources, defining source authority or mapping external fields to the canonical model. Analysis-only; ends with IMPLEMENTATION NOT AUTHORIZED until the user approves.
---

# Source Integration Protocol

> **This skill is a pre-implementation architecture gate for external data sources.**

## Core principle

> **The source does not define the canonical model. The audit problem defines the required evidence. The source provides evidence for that problem.**
>
> *La fuente no define el modelo canónico. El problema de auditoría define la evidencia necesaria. La fuente proporciona evidencia para resolver ese problema.*

This is a permanent architectural principle of the Agentic SEO Toolkit.

## Purpose, scope and limits

- **Purpose:** define the *method* for reviewing any external source before it is integrated, so every integration starts from audit questions and verified evidence, not from the columns of an export.
- **Use it when** you are about to:
  - study a tool, API, provider or dataset;
  - design a collector, normalizer or adapter;
  - import a CSV, JSON or other export, or consume an endpoint;
  - compare sources, define source authority, or map external data to the canonical model.
- **It produces:** a *Source Capability & Architecture Review* (output standard below), delivered in the conversation. It is persisted to `docs/` only if the user asks.
- **It does not:**
  - define the architecture of any specific tool;
  - implement collectors, normalizers or models;
  - change code, tests, ADRs or configuration;
  - commit.
- **It blocks implementation** whenever the Architecture Gate questions cannot be answered, or the user has not approved the review.
- **Relationship with `architecture-decision`:** this skill reviews the *source*. If the review concludes that the Toolkit architecture must change (a new model, boundary, protocol, storage behaviour or cross-layer rule), hand that change to the **`architecture-decision`** skill. Do not redesign architecture here.

## Mandatory order (no step may be skipped)

```text
DOCUMENTATION REVIEW → DATA/API REVIEW → CAPABILITY MATRIX → SEMANTIC REVIEW → SOURCE AUTHORITY
→ AUDIT QUESTIONS → RAW / NORMALIZED / ANALYSIS → CROSS-SOURCE REVIEW → ARCHITECTURE REVIEW
→ USER APPROVAL → IMPLEMENTATION
```

Nothing is implemented before the review is complete and the user explicitly authorizes it.

## Evidence labels (mandatory in every review)

| Label | Meaning |
|---|---|
| **[F] FACT** | backed by current official documentation or other verifiable evidence (cite it) |
| **[O] OBSERVATION** | seen directly in the real dataset, API response, export or repository code |
| **[I] INFERENCE** | a reasonable deduction from facts or observations |
| **[H] HYPOTHESIS** | plausible but not demonstrated |
| **[VR] VERIFICATION_REQUIRED** | not enough evidence |

- Never turn an [I] or an [H] into an [F].
- If something is unknown, say so. Never fill gaps with generic knowledge or model memory to make the architecture look complete.
- Recommendations are labelled **[R]**, as in `architecture-decision`, and are kept separate from evidence.

## Step 1 — Inspect the project first

Before reviewing the source, read what the Toolkit already decided and implemented. Do not rely on memory.
- `docs/DECISIONS.md` (ADRs);
- `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/COLLECTOR_ARCHITECTURE.md`;
- `docs/SOURCE_INVENTORY.md`, `docs/SOURCE_CAPABILITY_MATRIX.md`, `docs/REUSE_PLAN.md`, `docs/REUSE_INVENTORY.md`, `docs/ROADMAP.md`;
- `src/agentic_seo/models/`, `protocols.py`, `storage/`, `collectors/`, `normalizers/`, `web/`;
- `.importlinter`.

Identify which existing models, value objects and contracts already cover the source's concepts.

## Step 2 — Official documentation first

Consult the provider's **current official documentation** whenever it exists. Record the URL and the date consulted. Review, as applicable:
- capabilities, products, endpoints;
- parameters, dimensions, metrics, filters;
- pagination, authentication, limits and rate limits;
- errors and states;
- versions and schemas;
- export formats;
- update frequency and time windows;
- field semantics;
- availability per licence or plan;
- configuration, restrictions and version changes.

Rules:
- Do not infer semantics from a field name.
- Do not assume that two fields from different sources mean the same thing.
- Do not use model memory instead of official documentation when documentation is available.
- If documentation is unavailable or silent, mark **[VR]**.

## Step 3 — Real dataset / API

Documentation describes what the provider *claims*. The real data shows *how it actually arrives*. Review both, separately.

- Inspect the real artifact (CSV, JSON, XML, NDJSON, API response, export, HTML, webhook…):
  - encoding, separator and structure;
  - row and field counts;
  - fill rate and empty values;
  - distinct values, types and units;
  - relationships between fields;
  - which fields are derivable from others (verify numerically, do not assume).
- If no real data exists yet, mark **[VR]**. Do not invent a structure, and do not implement against a hypothetical one without declaring it.
- **Confidentiality** — `docs/DATA_GOVERNANCE.md` is the single normative source; the points below are an operational summary and do not add or override rules:
  - real client datasets live in git-ignored folders (e.g. `data/`) and never enter the repository, tests or docs;
  - in outputs, redact crawled domains, client names, IDs and site text;
  - test fixtures are always synthetic (`example.com`).

## Step 4 — Capability inventory

For each capability:

| Capability | Purpose | Documentation evidence | Actual data/API evidence | Licence/plan | Configuration dependency | Primary source | Availability | Limitations | Audit questions enabled |
|---|---|---|---|---|---|---|---|---|---|

The table does not decide what gets integrated; it only records what the source can provide.

## Step 5 — Licence / plan

For Free, Pro, Enterprise, Paid, API tiers or feature flags, record which capabilities are **actually** available at each level.
- Unverifiable → **[VR]**.
- Never build architecture around unverified capabilities.

## Step 6 — Semantic data review

For every relevant field, record: `field`, `type`, `meaning`, `unit`, `granularity`, `temporal semantics`, `nullable`, `availability`, `source`, `authority`, `limitations`.

Also classify it as exactly one of:
- **OBSERVED FACT:** the source observed it directly (e.g. a received status code);
- **DERIVED VALUE:** calculated from other data (lengths, ratios, percentages, counts);
- **TOOL INTERPRETATION:** the tool's own judgment or methodology (verdicts, scores, classifications);
- **MODEL INFERENCE:** produced by a statistical or ML model, including LLM output.

## Step 7 — Source authority

Determine the **semantic owner** of each datum. Verify authority against documentation; never assume it.

When a tool obtains data from another source, trace and keep the chain:

```text
ORIGINAL PROVIDER → AGGREGATION LAYER → TOOL → EXPORT/API → OUR RAW
```

- Never register an aggregator or interface as the owner of data that belongs to another provider.
- Never duplicate a source as if it originated the data.
- Provenance must preserve the original provider.

## Step 8 — Audit questions first

Invert the usual reasoning. Start from the SEO/GEO audit questions the Toolkit must answer, not from "what does this tool export":

```text
Audit Question → Required Evidence → Available Sources → Best Source → Acquisition → Normalization → Analysis → Finding
```

For each capability, state:
- which question it answers;
- which evidence it provides;
- its SEO relevance, GEO relevance and business relevance.

A capability that answers no audit question is not integrated.

## Step 9 — RAW / NORMALIZED / ANALYSIS classification

Classify every datum into exactly one category:

| Category | Rule |
|---|---|
| **RAW** | Keep the original as acquired, for reproducibility, audit, traceability, re-analysis, debugging, evidence or reconstruction. RAW is always the source of truth. |
| **NORMALIZED** | Only when the datum is a semantically stable entity or fact that is useful to the common model and reusable independently of the tool. |
| **ANALYSIS** | Metrics, aggregations, classifications, diagnoses, inferences, comparisons, calculations over multiple entities, or anything whose result depends on a Run. |
| **TOOL-SPECIFIC** | Semantics owned by the provider, with no stable canonical equivalent (proprietary scores, methodology-bound values). Stays in RAW, attributed to the tool. |
| **NOT NEEDED** | Redundant, fully derivable, no relevant audit question, no evidential value. It remains inside the physical RAW if the file contains it, with no further representation. |

- **Never normalize a field only because it exists in an export.**
- **One column ≠ one domain model.**

## Step 10 — Source-independent model and cross-source comparison

Before proposing any NORMALIZED concept, ask: *does the same concept already exist in another source or in the model?*

If it does:
- compare the semantics;
- decide equivalence;
- identify differences;
- define authority;
- define the join key;
- confirm it is really the same phenomenon.

When several sources describe the same phenomenon, compare:
- definition and methodology;
- granularity, timestamp, sampling and population;
- coverage, units and missingness;
- limitations and authority.

Rules:
- The canonical model is **source-independent** whenever that is semantically possible, but **never force artificial equivalence**. If two sources observe different things, keep them distinct.
- Never join or merge data only because a URL, a name, a number or a field name matches. Equivalence must be justified semantically.

## Step 11 — Acquisition context, versioning and reproducibility

Identify what must be kept to answer *"why did we obtain this datum?"* and *"can we reproduce or reinterpret it?"*. Where relevant, record:
- provider; API, tool, export and schema versions;
- licence or plan, configuration and feature flags;
- rendering mode;
- acquisition timestamp and **timezone**;
- request and export parameters;
- the transformation applied.

Never assume a collection can be interpreted correctly without knowing the conditions under which it was produced.

## Special rules

- **Tools with several exports:**
  - list every export that exists;
  - for each one, record what it contains, overlaps, complements, requires (licence) and provides as primary evidence, and what can be derived from another export.
  - Goal: the necessary evidence with the minimum reasonable redundancy, not importing every export.
- **Rendering:**
  - treat different representations of a resource (e.g. RAW HTML vs RENDERED DOM) as potentially different observations. Never assume they are equal.
  - For each representation, analyse what changes, when it is produced, which content, links and elements appear, and which configuration produces it.
- **Aggregators:** apply Step 7 fully and keep the original provider in provenance.

## Respecting the current architecture

- Layers:

  ```text
  RAW → NORMALIZED → ANALYSIS → FINDINGS → DIAGNOSIS → RECOMMENDATION
  ```

  Acquisition:

  ```text
  Source → Collection → RawArtifact
  ```

  Do not collapse layers.
- Keep these concepts separate:
  - **Source** = semantic provider or origin;
  - **Collection** = one concrete acquisition;
  - **RawArtifact** = the physical acquired object;
  - **Collector** = the mechanism that performs the acquisition;
  - **Tool** = an external system that provides capabilities or data.
  - Collector ≠ Source.
- **Provenance:** every NORMALIZED decision must answer:
  - from which RAW, which Collection and which Source it comes;
  - which transformation produced it;
  - whether it can be reconstructed.

  Do not implement provenance here. Require the integration to follow the provenance semantics already defined by the project's ADRs.
- Do not introduce LangGraph, LangChain, MCP, LLMs or agents into the deterministic layers as part of a source integration.
- **No over-modeling:**
  - no model per column and no entity per metric;
  - no concepts duplicated across tools;
  - no tool interpretation promoted to canonical fact;
  - no abstraction before it is needed, and no future model without evidence;
  - no design built exclusively around one tool.

## Architecture Gate (all must be answered before implementation)

1. Which audit problem does it solve?
2. Which evidence does it provide?
3. Which official documentation backs each capability?
4. Which real dataset, API response or export was inspected?
5. Who is the authority for each datum?
6. What belongs to RAW?
7. What belongs to NORMALIZED?
8. What belongs to ANALYSIS?
9. What is tool-specific?
10. What is derivable?
11. What is redundant?
12. What limitations exist?
13. Which configuration or acquisition context is needed?
14. Which dependencies on other sources exist?
15. What remains unverified?
16. Which architecture changes are required? (Hand these to `architecture-decision`.)
17. What must stay out of scope?

**If any question cannot be answered: DO NOT IMPLEMENT.**

## Output standard

```text
# Source Capability & Architecture Review — <source>

## 1. Executive Summary
## 2. Official Documentation            (URLs + date consulted)
## 3. Actual Dataset/API/Export         (or [VR] if none yet)
## 4. Capability Inventory
## 5. Licence / Plan
## 6. Data Semantics
## 7. Source Authority
## 8. Audit Questions
## 9. RAW / NORMALIZED / ANALYSIS / TOOL-SPECIFIC / NOT NEEDED
## 10. Cross-Source Comparison
## 11. Current Architecture Coverage    (existing models and contracts that already fit)
## 12. Missing Concepts                 (gaps; do not solve them here)
## 13. Risks and Limitations
## 14. Verification Required
## 15. Architectural Recommendations    ([R]; architecture changes → architecture-decision)
## 16. Implementation Gate              (the 17 gate questions, answered or blocked)
```

The structure may be adapted when a source requires it. Evidence labels are always mandatory.

## Stop condition

This skill is analysis-only. Never modify code, tests, ADRs, configuration or repository state while it is active. End every review with:

```text
IMPLEMENTATION: NOT AUTHORIZED

Gate status: PASSED / BLOCKED
Blocking items: ...
Decisions requiring user approval: ...
Proposed next step: ...
```

Implementation starts only after a later, explicit user instruction authorizes it.
