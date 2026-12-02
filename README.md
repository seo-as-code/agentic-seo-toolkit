# Agentic SEO Toolkit

**An evidence-first platform for SEO, GEO and AI-visibility audits, built specification-first, where every finding can
be traced back to the exact raw data that supports it.**

> **Status: active development, pre-alpha.** The acquisition and normalization infrastructure is implemented and
> tested; the analysis domains are specified or planned. This repository shows how the system is being designed and
> built, not a finished product. See [Status](#status-at-a-glance) and [`PROJECT_STATE.md`](PROJECT_STATE.md).
>
> *Leer en español: [README.es.md](README.es.md).*

---

## Why this project exists

Most SEO and GEO audits mix three things that should be kept apart: **what the data says**, **what someone thinks it
means** and **what should be done about it**. Numbers in a slide rarely trace back to the export they came from, the
same audit run twice does not give the same result, and AI-generated audits sound confident without showing their
evidence.

Agentic SEO Toolkit is an attempt to fix that at the architecture level:

- **URL / domain + project context in → prioritised, evidence-backed actions out.** The project context matters:
  brand, competitors, markets, languages, connected accounts and prompt sets decide what can honestly be analysed.
- **Every recommendation is traceable**: Recommendation → Diagnosis → Finding → Evidence → normalized object →
  raw artifact (content-addressed with sha256) → acquisition → source.
- **Deterministic core first.** Acquisition, normalization, metrics and rules are reproducible and explainable without
  LLMs. Language models and agents come later, on top, and only where an evaluation harness shows they beat a fixed
  workflow.
- **Honest epistemics.** The system separates *observed*, *derived*, *estimated* and *inferred* claims, and never
  treats "no data" as "zero".

### Target scope: five domains

| Domain | Question it answers | Typical evidence |
|---|---|---|
| Technical & on-page SEO | Can search engines and AI crawlers fetch, render, index and understand the site? | own crawler, crawl exports, field and lab performance data |
| Search performance | How does the site actually perform in search? | Search Console, analytics |
| Search intelligence | What does the search landscape look like (SERPs, keywords, competitors, features)? | SERP and keyword data providers |
| AI visibility / GEO | How does a brand appear, get cited or get recommended in AI answers? | AI answers collected with a versioned prompt set |
| Local & entity | Is the entity consistent and present across listings and directories? | business profiles, listing platforms |

The domains **share the evidence infrastructure but not their models**: search performance and AI visibility never
share metrics or analysis logic. Product direction: [`docs/PRODUCT_VISION.md`](docs/PRODUCT_VISION.md) (draft).

---

## Status at a glance

*Last validated state: November 2026 (development currently paused at a clean checkpoint).*

| Area | State | Where to look |
|---|---|---|
| Phase 0: architecture, typed contracts, offline vertical slice (synthetic CSV → normalized data → metric → rule → finding → integrity-checked JSON report) | **Implemented and validated** | [`docs/PHASE0_REPORT.md`](docs/PHASE0_REPORT.md), `tests/test_vertical_slice.py` |
| Acquisition infrastructure: `Source` → `Collection` (lifecycle, attempts, request fingerprint) → `RawArtifact`; append-only storage; project isolation | **Implemented and validated** | ADR-033, ADR-034, `src/agentic_seo/storage/` |
| Native crawler: HTTP fetch, crawl inventory, robots.txt (RFC 9309), sitemaps, coverage report, politeness limits | **Implemented and validated** | ADR-035, `src/agentic_seo/collectors/`, `src/agentic_seo/web/` |
| Normalized crawl model: `CrawlResource`, `HttpResponseFacts`, `HtmlDocument`, `Link`; deterministic ids; idempotent writes | **Implemented and validated** | ADR-036, ADR-037, `src/agentic_seo/normalizers/http_exchange.py` |
| Generic acquisition & normalization contracts (SPEC-PIPE-001) | **Verified and authorized; layer L0 implemented and validated; L1–L5 next** | [`docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md`](docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md) |
| Analysis entry: `Run`, `Observation`, `Analyzer`, `Rule` (SPEC-PIPE-002) | **Under review** | [`docs/specifications/ANALYSIS_ENTRY.md`](docs/specifications/ANALYSIS_ENTRY.md) |
| Crawl-export integration (desktop crawler CSVs) | **Specified, blocked on evidence, parked** | [`docs/specifications/SF_INTEGRATION.md`](docs/specifications/SF_INTEGRATION.md) |
| Search performance, search intelligence, AI visibility, local & entity domains | **Designed (sources, models, priorities); not implemented** | `docs/SOURCE_*.md`, [`docs/SEARCH_INTELLIGENCE.md`](docs/SEARCH_INTELLIGENCE.md) |
| LLM interpretation, agents | **Deliberately not started**: gated by an evaluation harness | [`docs/ROADMAP.md`](docs/ROADMAP.md) |

**Quality gates (local run, Python 3.13):** 653 tests passing (1 real-network test skipped by design) ·
`ruff` clean · `mypy` clean (strict on models and protocols) · `import-linter` 8/8 architecture contracts kept.
The same checks run in CI on every push.

**Size:** ~6k lines of Python in `src/`, ~5k lines of tests, ~11k lines of design documentation, 43 architecture
decision records, 3 formal specifications, 55 generated JSON Schemas.

---

## Architecture

Target pipeline. Colour shows the current state.

```mermaid
flowchart TD
    IN["URL / domain + project context"]
    RUN["Run · deterministic workflows"]
    ACQ["Acquisition<br/>Source → Collection → RawArtifact"]
    NORM["Normalization per Collection<br/>+ NormalizationOutcome"]
    EV["Evidence & provenance"]
    TECH["Technical & on-page SEO"]
    PERF["Search performance"]
    INTEL["Search intelligence"]
    AIV["AI visibility / GEO"]
    LOC["Local & entity"]
    RULES["Metrics & rules (deterministic)"]
    FIND["Findings"]
    DIAG["Diagnosis"]
    IMPACT["Business impact"]
    REC["Recommendations → action plan"]
    OUT["Report · dashboard · API"]
    REM["Re-measurement → new Run"]
    AGENT["Agentic layer (future, gated by evaluation)"]

    IN --> RUN
    RUN --> ACQ
    ACQ --> NORM
    NORM --> EV
    EV --> TECH
    EV --> PERF
    EV --> INTEL
    EV --> AIV
    EV --> LOC
    TECH --> RULES
    PERF --> RULES
    INTEL --> RULES
    AIV --> RULES
    LOC --> RULES
    RULES --> FIND
    FIND --> DIAG
    FIND --> IMPACT
    DIAG --> REC
    IMPACT --> REC
    REC --> OUT
    OUT -.-> REM
    REM -.-> RUN
    AGENT -.-> RUN

    classDef done fill:#1f7a4d,stroke:#145233,color:#ffffff
    classDef progress fill:#b7791f,stroke:#7c5212,color:#ffffff
    classDef planned fill:#4a5568,stroke:#2d3748,color:#ffffff
    class ACQ,EV done
    class NORM,RUN,RULES,FIND,OUT progress
    class IN,TECH,PERF,INTEL,AIV,LOC,DIAG,IMPACT,REC,REM,AGENT planned
```

<sub>Green: implemented and validated · amber: partly implemented (contracts and a working slice exist, the generic
version is in progress) · grey: specified or planned.</sub>

### Layers and the rules that keep them apart

```text
RAW DATA        immutable, content-addressed (sha256), stored per acquisition
   ↓ collectors      acquire only; never interpret
NORMALIZED      typed models, deterministic ids, explicit "not authoritative" fields
   ↓ normalizers     pure functions of the raw bytes; one outcome record per normalization
ANALYSIS        observations and metrics, no judgements
   ↓ analyzers
RULES           deterministic checks with typed parameters → findings + evidence
   ↓ rules
FINDINGS → DIAGNOSIS → RECOMMENDATION   (interpretation with LLMs only later, and evaluated)
   ↓
REPORT          pinned manifest of entity revisions, assembled and integrity-checked
```

These boundaries are **enforced, not just documented**: 8 `import-linter` contracts (run as a test) forbid, for
example, the model layer importing anything else, any layer importing a later one, and the deterministic layers
importing LLM SDKs. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## How the work is planned and run

This project is also an experiment in **disciplined, AI-assisted engineering**: code is written together with an AI
coding agent (Claude Code), but every step goes through explicit human decision gates.

### Specification-driven lifecycle

```text
DISCOVER → SPECIFY → VERIFY → DECIDE → AUTHORIZE → IMPLEMENT → TEST → VALIDATE → FREEZE
```

- Nothing is implemented without a specification in state `VERIFIED` and an explicit `AUTHORIZED` decision.
- A verification pass never accepts decisions or authorizes code; open questions are recorded, not silently resolved.
- Implementation happens in **layers with gates** (for SPEC-PIPE-001: L0 → L5). Each layer is implemented, tested and
  validated against the specification before the next one starts. If a layer fails, work stops and the problem is
  classified (implementation defect, specification contradiction, missing contract, unresolved decision, test defect).

### Decisions and specifications

- [`docs/DECISIONS.md`](docs/DECISIONS.md): **43 architecture decision records** (ADR-001 … ADR-043). Each one
  states context, problem, options considered, decision, consequences and invariants. ADR-032 is formally deferred,
  ADR-042 and ADR-043 are proposed, the rest are accepted.
- [`docs/specifications/`](docs/specifications): formal specifications with contracts, invariants and acceptance
  criteria mapped to tests. SPEC-PIPE-001 went through three verification rounds before being accepted.
- [`PROJECT_STATE.md`](PROJECT_STATE.md): the single source of truth for what is decided, verified, implemented and
  next. [`docs/checkpoints/`](docs/checkpoints): hand-off notes between working sessions.

### Rules for the AI agent

[`AGENTS.md`](AGENTS.md) is the operating manual the agent must follow: no implementation without specification,
epistemic labels on every claim (fact / observation / inference / hypothesis), "uncertainty → stop", a fixed format
for reporting contradictions, data-confidentiality rules, and no commits without the owner's instruction. Two reusable,
analysis-only skills live in [`.claude/skills/`](.claude/skills): one for architecture decisions and one as a gate
before integrating any external data source.

### Data governance

No client data, crawled domains or credentials ever enter the repository, tests or docs. Fixtures are synthetic
(`example.com`); real exports live in git-ignored folders. Tests block network access (rule T-17).
See [`docs/DATA_GOVERNANCE.md`](docs/DATA_GOVERNANCE.md).

---

## Engineering highlights

| Topic | What was done | Reference |
|---|---|---|
| Immutable, traceable raw data | raw bytes stored per acquisition and addressed by sha256; entities are append-only revisions; projects are isolated in storage | ADR-009, ADR-019, ADR-033, ADR-034, `storage/filesystem.py` |
| Acquisition is not analysis | `Source`, `Collection`, `RawArtifact` and `Run` are separate concepts with separate lifecycles | ADR-025, ADR-026 |
| Reproducible normalization | deterministic ids from declared inputs only; idempotent writes (same data = no-op, different data = conflict) | ADR-036, ADR-037 |
| Failure taxonomy | framing failure → `rejected` record; defective unit → counted discard; system failure → exception, nothing persisted; a defect in what the source sent is data, not an error | ADR-039, ADR-041 |
| Absence is explicit | a field can be `not_supported`, `not_available` (with a reason) or `mapping_unverified`; missing data is never read as zero | ADR-028, ADR-036, ADR-039 |
| Polite, reproducible crawler | robots.txt per RFC 9309, rate limit, explicit user agent and limits, all part of the request fingerprint; coverage report of failed and skipped units | ADR-035 |
| Measurement kinds | 13 closed kinds (field, lab, crawl observation, SERP observation, third-party estimate, AI answer…) that must not be mixed silently | `docs/COLLECTOR_ARCHITECTURE.md` §7 |
| Confidence is not truth | `confidence` always declares its method; an LLM's self-reported confidence does not count | ADR-013 |
| Evidence on two axes | nature (observational, experimental, derived) is separate from origin (collector, rule, human…); an LLM does not produce evidence | ADR-014 |
| Architecture as tests | import contracts, including a custom contract that forbids specific SDK sub-modules in deterministic layers | ADR-010, ADR-024, `tools/import_contracts.py` |

---

## A 10-minute tour for reviewers

1. [`PROJECT_STATE.md`](PROJECT_STATE.md): where the project stands and why.
2. [`docs/PRODUCT_VISION.en.md`](docs/PRODUCT_VISION.en.md): what it is meant to become.
3. [`docs/ARCHITECTURE.en.md`](docs/ARCHITECTURE.en.md), [`docs/DATA_MODEL.en.md`](docs/DATA_MODEL.en.md) and [`docs/DECISIONS.md`](docs/DECISIONS.md) (start with ADR-025
   and ADR-034 to ADR-041).
4. [`docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md`](docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md):
   a complete specification with contracts, invariants, layered plan and acceptance criteria.
5. Code: [`models/collection.py`](src/agentic_seo/models/collection.py),
   [`storage/filesystem.py`](src/agentic_seo/storage/filesystem.py),
   [`collectors/native_crawler.py`](src/agentic_seo/collectors/native_crawler.py),
   [`normalizers/http_exchange.py`](src/agentic_seo/normalizers/http_exchange.py),
   [`models/normalization.py`](src/agentic_seo/models/normalization.py).
6. Tests: [`tests/test_acquisition.py`](tests/test_acquisition.py),
   [`tests/test_crawl_normalization.py`](tests/test_crawl_normalization.py),
   [`tests/test_architecture.py`](tests/test_architecture.py).

The key documents are available in English: [product vision](docs/PRODUCT_VISION.en.md), [architecture](docs/ARCHITECTURE.en.md), [data model](docs/DATA_MODEL.en.md), [roadmap](docs/ROADMAP.en.md) and [project state](PROJECT_STATE.md). The remaining design documents (ADRs, specifications, source studies) are written in Spanish; code, identifiers, docstrings and commit messages are in English.

---

## Repository map

```text
src/agentic_seo/
├── models/        typed data contracts (Pydantic v2); imports nothing else from the package
├── protocols.py   layer interfaces (Collector, Normalizer, Analyzer, Rule, Interpreter, Repository, Reporter)
├── collectors/    native crawler, acquisition runner and lifecycle, HTTP transport (stdlib + fake), clock
├── web/           pure web logic: URL normalization, robots.txt, sitemaps, HTML extraction, headers, links
├── normalizers/   crawl normalizer (HTTP exchange → CrawlResource / HtmlDocument); Phase 0 CSV normalizer
├── analyzers/     Phase 0 slice analyzer
├── rules/         Phase 0 slice rule
├── storage/       filesystem repository: append-only entities, raw per acquisition, idempotent writes
├── reports/       report assembler (pinned manifest + integrity checks) and JSON reporter
├── catalog/       controlled catalogue of finding codes
├── settings.py    configuration (defaults < YAML < environment)
├── logging.py     structured JSON logging with secret redaction
└── agents/ workflows/ interpreters/ sources/   reserved for later phases, intentionally empty
tests/             653 tests: models, contracts, architecture, crawler, normalization, storage, provenance, slice
docs/              architecture, decisions, specifications, roadmap, sources, data model, schemas/
scripts/           JSON Schema export
tools/             custom import-linter contract
```

---

## Quickstart

Requires Python ≥ 3.11 (CI runs 3.13). No credentials, accounts or network access are needed.

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"     # Windows: .venv\Scripts\python
.venv/bin/python -m pytest                      # includes the end-to-end vertical slice
.venv/bin/lint-imports                          # 8 architecture contracts
.venv/bin/ruff check src tests scripts tools
.venv/bin/mypy
.venv/bin/python scripts/export_schemas.py      # regenerates docs/schemas/
```

The vertical slice runs in `tests/conftest.py::run_vertical_slice` and is checked by `tests/test_vertical_slice.py`
and `tests/test_provenance.py`. Optional configuration: copy `config/project.example.yaml` to
`config/<project>.yaml` and `.env.example` to `.env`.

---

## Roadmap (direction, not a commitment)

| Step | Content |
|---|---|
| 0 · Foundations | SPEC-PIPE-001 layers L1–L5 (catalogues, collector contract, normalization driver, storage indices, contract tests), then SPEC-PIPE-002 (Run, Observation, analysis entry) |
| 1 | URL → crawl → normalization → technical SEO analysis → findings → recommendations → report |
| 2–4 | Search intelligence, search performance with business impact and history, AI visibility, local & entity (order still open) |
| Before any critical LLM use | Evaluation harness: gold sets, human annotation, quality gates |
| Later | LLM-assisted diagnosis (evaluated), then an agentic orchestration layer on top of the deterministic workflows |

Details: [`docs/ROADMAP.en.md`](docs/ROADMAP.en.md) and [`docs/PRODUCT_VISION.en.md`](docs/PRODUCT_VISION.en.md) §12.

---

## Related projects

- **AI Search Diagnostic Lab**: a controlled research lab that builds its own corpus, ground truth and retrieval
  pipelines to study how evidence is retrieved and used, without querying real AI engines. Its methodology informs
  the evaluation approach here (publication in preparation).
- **GEO Gauntlet**: a methodology for measuring how a brand appears in AI-generated answers: prompt design,
  repetitions, scoring and reporting (publication in preparation).

## Author and licence

Designed and built by **Emanuel (SEO as Code)**.

Copyright © 2026. All rights reserved. The source is published so it can be read and evaluated; it is not licensed for
reuse. See [`LICENSE`](LICENSE). For questions or permissions, contact the author through GitHub.
