# Architecture

> English translation of [`ARCHITECTURE.md`](ARCHITECTURE.md). The Spanish version is the reference; if they differ,
> the Spanish one prevails.

## 1. Principle: keep layers apart

```text
RAW → NORMALIZED → ANALYSIS → RULES → FINDINGS → LLM INTERPRETATION → DIAGNOSIS → RECOMMENDATION → AGENT DECISION
```

- An LLM does **not** replace a deterministic rule when the problem can be solved deterministically (ADR-006).
- **Analyzers** compute metrics; they **make no judgements**.
- **Rules** compare metrics with configured thresholds and emit `Evidence` + `Finding`.
- **Interpreters** (future) consume findings + evidence and produce draft `Diagnosis` objects, always with an
  `LLMCall`. An LLM never produces `Evidence` (ADR-014).

## 2. Responsibilities per layer

| Layer | Input → output | Forbidden |
|---|---|---|
| `sources/` | provider descriptors (`Source` = who provides the data) | extraction logic |
| `collectors/` | a `Collection` (acquisition) → immutable `RawArtifact`s; `AcquisitionRunner` drives the lifecycle; interchangeable HTTP transport (ADR-035) | transforming, diagnosing, creating normalized models |
| `web/` | pure web logic: URLs, robots.txt (RFC 9309), links, sitemaps, bounded decoding (ADR-035) | I/O, network, importing other subpackages |
| `normalizers/` | `RawArtifact` → normalized entities (`SearchPerformance`, `CrawlResource`, `HtmlDocument`…), without a run; native HTTP exchanges go through their own boundary (ADR-036) | judgements, thresholds, metrics, aggregates |
| `analyzers/` | normalized entities → `Metric` (inside a `Run`) | emitting findings |
| `rules/` | `Metric` + `RuleParams` → `RuleResult(findings, evidence)` | LLMs, reading `settings` |
| `interpreters/` | `Finding` + `Evidence` → `Diagnosis` (draft) | creating `Evidence` |
| `agents/` | `WorkflowState` → choose a `ToolSpec` → evaluate the `ToolResult` | (Phase 0: empty) |
| `workflows/` | complete processes (Discovery → Technical → Content → Entity → GEO → Diagnosis → Recommendations) | (Phase 0: empty) |
| `storage/` | persistence of entities (revisions), raw data and state | business logic |
| `reports/` | `AuditReport` → `AuditReportView` → format | recomputing analysis |

`protocols.py` defines the signatures. Implementations conform structurally (duck typing), not by inheritance.

## 3. Dependency contracts (verified)

`.importlinter` defines 8 contracts, checked by `lint-imports` (run from the repository root) and by
`tests/test_architecture.py`:

1. `models` imports no other `agentic_seo` subpackage.
2. Pipeline layers, top to bottom: `reports`, `interpreters`, `rules`, `analyzers`, `normalizers`, `collectors`. No
   layer imports a later layer of the flow.
3. Nobody imports `agents` or `workflows`.
4. `collectors`, `normalizers`, `analyzers` and `rules` import no LLM library (`openai`, `anthropic`, `langchain`,
   `langchain_core`, `langgraph`, `litellm`, `vertexai`).
5. `normalizers`, `analyzers` and `rules` import no Google SDK: only collectors call Google APIs (ADR-024).
6. Custom contract `forbidden_external_submodules` (`tools/import_contracts.py`): the four deterministic layers do not
   import `google.genai`, `google.generativeai`, `google.ai.generativelanguage`, `google.cloud.aiplatform` or
   `vertexai`. The GSC/GA4 clients (`google.oauth2`, `google.analytics.*`, `googleapiclient`) remain allowed in
   collectors (ADR-024).
7. `web` imports no other `agentic_seo` subpackage (ADR-035).
8. `web` and `collectors` import no third-party HTTP/HTML library (`requests`, `httpx`, `urllib3`, `aiohttp`, `bs4`,
   `lxml`, `html5lib`): stdlib only in phase 1B.2 (ADR-035).

In addition, **T-17**: the test suite blocks sockets and DNS; no test depends on the real network.

`protocols.py` imports `AuditReportView` only under `TYPE_CHECKING` (spec §33.1), so there is no runtime cycle
between `protocols` and `reports`.

## 4. Vertical slice flow

```text
tests/fixtures/gsc_sample.csv (synthetic, 20 rows)
  → Source "fixture" (provider) + Collection (acquisition, capability search.performance)
  → Collection requested → acquiring   (revisions 1-2)
  → FilesystemRepository.ingest_file   → RawArtifact in collections/<collection_id>/raw/ [collector "fixture"]
  → ok attempt + raw listed → complete (revisions 3-5)
  → GscCsvNormalizer.normalize         → 20 SearchPerformance [normalizer]
  → SearchCtrAnalyzer.analyze(run)     → 8 Metric         [analyzer; first object with a run_id]
  → CtrOpportunityRule.evaluate        → 4 Evidence + 2 Finding [rule]
  → Run revision 2 (status=completed)
  → Diagnosis + Recommendation (by hand, in the test)
  → build_audit_report                 → AuditReport (pinned refs + content_hash + reporter step)
  → ReportAssembler.assemble           → AuditReportView (+ reverse lineage)
  → JsonReporter.render                → <output_path>/<project_id>/<report_id>.json
```

## 5. Provenance (ADR-005, ADR-018, ADR-026, ADR-033)

Traceability is a **model**, not a logging convention. Each layer builds the `Provenance` of its outputs as the union
of the `Provenance` of its inputs plus its own `TransformationStep` (`compose_provenance`). In the slice:

```text
RawArtifact.provenance       = [ingest]                          run_id = None (acquisition)
SearchPerformance.provenance = [ingest, normalize]               run_id = None (acquisition)
Metric.provenance            = [ingest, normalize, analyze]      run_id = <run> (analysis)
Evidence/Finding.provenance  = [ingest, normalize, analyze, rule] run_id = <run> (analysis)
```

Every `Provenance` carries `source_ids` (providers), `collection_ids` (acquisitions), `raw_artifact_ids` (physical
artifacts), `run_id` (only on analysis objects) and `steps`. **`source_id` always means the provider**
(`Source.id`); the concrete raw is `raw_artifact_id` and the acquisition is `collection_id` (ADR-033). Trace:
`source_id → collection_id → raw_artifact_id`.

| Question | Where it is answered |
|---|---|
| Where did this data come from? | `provenance.raw_artifact_ids` → `RawArtifact.raw_location` + `raw_hash` → `collection_id` → `Collection.source_id` → `Source` (provider) |
| Which tool produced it? | `TransformationStep.producer_id` / `producer_version` |
| When was it obtained? | `RawArtifact.acquired_at`, `Collection.requested_at` / `started_at` / `finished_at`, `CollectionAttempt.at`, `TransformationStep.executed_at` |
| Was everything obtained? Were there retries? | `Collection.status` + `Collection.attempts[].outcome` (ADR-028, ADR-034) |
| Was the same thing requested before? | `Collection.request_fingerprint` (recognition, never merging; ADR-034) |
| Which transformations did it go through? | `Provenance.steps` (in order) |
| Which rule used it? | `Finding.rule_id` / `rule_version`; thresholds in `steps[-1].parameters` |
| Which diagnosis used it? | `Diagnosis.supporting_finding_ids`, `Diagnosis.evidence` |
| Which recommendation depends on it? | `Recommendation.supporting_diagnosis_ids`; reverse index `AuditReportView.lineage` |

Logs (`agentic_seo.logging`) are for debugging. Lineage is never reconstructed by parsing logs.

## 6. State and storage (ADR-009, ADR-019, ADR-022, ADR-033, ADR-034)

```text
<storage.path>/<project_id>/
├── objects/<ModelName>/<id>.jsonl          one line per revision, append-only
├── collections/<collection_id>/raw/        RAW of the acquisition: <sha256><ext>, immutable
└── runs/<run_id>/state.json                WorkflowState of the analysis (no raw)
```

- **Collection = acquisition; RawArtifact = physical result; Run = analysis.**
- Raw data belongs to the **Collection**, never to the Run: one collection feeds several runs without duplicating raw.
- Deterministic physical name `<sha256><ext>` (hash of the bytes, extension of the original name). The logical
  identity (`RawArtifact.id`) and the physical name are different concepts.

**Acquisition (ADR-034), enforced by `FilesystemRepository`:**

- **Lifecycle** of a `Collection`: `requested → acquiring → complete | partial | failed`, and
  `requested → not_attempted`. Each step is a new revision; terminal states are final. Retries are `attempts[]`
  inside the same collection. An empty response is `complete` with an `ok_empty` attempt (there is no "empty" state).
- **Three separate levels:** `CollectionStatus` (the acquisition), `AcquisitionOutcome` (each attempt) and, once
  `Observation` exists, `DataAvailability` (the data). `DataAvailability` is deferred.
- **Append-only:** revision 1 is `requested`; each following revision is a legal transition, does not change the
  identity of the acquisition (`project_id`, `source_id`, `capability_id`, `requested_at`, `request`,
  `request_fingerprint`) and only adds attempts and raws.
- **Raw:** bytes are written (`ingest_bytes`, `ingest_file`) and `RawArtifact`s are stored only while the collection
  is `acquiring`. A `RawArtifact` is immutable (revision 1 only); its file must live under
  `collections/<collection_id>/raw/` with the declared hash and size (`read_raw_bytes` verifies them).
- **Project isolation:** a repository serves a single project. A `Collection` from another project cannot be stored
  or read, and a `RawArtifact` cannot be stored without its `Collection` in this project
  (`RawArtifact → collection_id → Collection.project_id`).
- **Idempotency = recognition, not merging:** `find_collections_by_fingerprint` recognizes repeated requests;
  `find_raw_artifacts_by_hash`, identical content. Same hash ≠ same collection: each acquisition keeps its
  collection, its `RawArtifact` and its file. Only inside one collection do identical bytes share a physical file
  (with distinct `RawArtifact`s).

**Native crawler (ADR-035):** Source `native_crawler` (`SourceType.CRAWLER`), capabilities `http.page_fetch`,
`crawl.page_inventory`, `crawl.robots` and `crawl.sitemap`. Acquisition only.

```text
NativeCrawler.new_collection(project, capability, urls, **policy)   → requested Collection (policy in the request)
NativeCrawler.acquire → AcquisitionRunner.run
   → acquiring
   → per origin: robots.txt → RawArtifacts (body + envelope)
   → per frontier URL: scope → robots → limits → HttpTransport.send (redirects not followed)
       → body RawArtifact (byte-exact) + JSON envelope RawArtifact (status, headers, timings, body_sha256)
       → 3xx: enqueue Location · 2xx HTML: extract links for the frontier · 2xx sitemap: enqueue <loc>
   → attempt (ok | transport failure) + CoverageReport (obtained, failed, skipped, truncated, gaps)
   → complete | partial | failed
```

- A received HTTP status is **data**. A transport failure (DNS, connection, TLS, timeout) goes to `failed_units` +
  `AcquisitionOutcome`. A URL not requested because of a policy goes to `skipped_units` with a `SkipReason`.
- robots.txt is mandatory (RFC 9309, own matcher). 5xx, 429 or no response = everything disallowed; other 4xx =
  everything allowed.

- Entities are immutable. A state change creates a **new revision** with the same `id`.
- `put` rejects out-of-sequence revisions; `get` returns the latest or the requested one.
- `AuditReport` pins `"<id>@<revision>"`: a report reproduces exactly even if the entities evolve. `content_hash`
  detects objects altered on disk.
- `WorkflowState` is the (mutable, serializable) state future workflows and agents will use. It is independent of the
  orchestration framework.

## 6.1 Crawl normalization (ADR-036, ADR-037)

```text
Collection (native_crawler) raws
  → resolve_exchanges          pairs envelope + body (same collection, url, role and body_sha256)
  → normalize_exchange         CrawlResource (+ HttpResponseFacts, document_status, unavailable)
                               + HtmlDocument (+ Link[]) if there is an HTML representation, whatever the HTTP status
  → put_idempotent             deterministic identity: repeating the normalization is a no-op
```

- **RAW → NORMALIZED:** only facts the source stated or the document contains, extracted deterministically. No
  judgements (indexability), aggregates (inlinks) or metrics (word count).
- **NORMALIZED → ANALYSIS:** `LinkEdge` (the graph) and all aggregates are computed inside a Run and are not persisted
  as facts. Their persistent outputs are `Metric`, `Evidence` and `Finding`.
- **Normalized URL** (technical key) ≠ **canonical URL** (`rel=canonical`, an SEO signal).
- **Absence:** `unavailable` separates `not_supported` and `not_available` from observed absence.

## 7. How existing capabilities will be brought in

```text
existing capability → adapter (Collector and/or Normalizer) → internal contract
existing GSC script → GscCollector + normalizer → SearchPerformance
```

See `REUSE_INVENTORY.md`. Before implementing anything new: search, evaluate reuse, decide adapter/refactor, and only
then write code.

## 8. Target architecture approved in Phase 1A (partially implemented)

> Sections 1–7 describe what is **implemented** (Phase 0 + ADR-033). This section describes the **target approved** at
> the close of Phase 1A (ADR-025 to ADR-031; ADR-032 deferred). It is implemented from Phase 1B.1 onwards. Details in
> `COLLECTOR_ARCHITECTURE.md`.
>
> **Already implemented (ADR-033, ADR-034):** `Source` as provider, `Collection` with lifecycle, attempts,
> `request_fingerprint` and `raw_artifact_ids`, `RawArtifact`, raw in `collections/<collection_id>/raw/`, project
> isolation and acquisition vs analysis provenance; `CoverageReport` and the native crawler (ADR-035, acquisition
> only). **Pending:** `DataAvailability`, `duplicate_of`, `Run.consumed_collection_ids`, catalogues (1B.4) and the
> remaining collectors. D-1 decided and implemented in ADR-036 (1B.3a).

```text
                           PROJECT
                              │
                ┌─────────────┴─────────────┐
                │                           │
          ACQUISITION                    ANALYSIS
                │                           │
          COLLECTION                      RUN
                │                           │
        ┌───────┴───────┐          ┌───────┴────────┐
        │               │          │                │
      SOURCE       RAW ARTIFACT  COLLECTIONS      ANALYSIS
        │                          consumed          │
        │                                           ▼
        ▼                                      OBSERVATION
   CAPABILITY                                       │
                                                   ▼
                                                EVIDENCE
                                                   │
                                                   ▼
                                                 FINDING
                                                   │
                                                   ▼
                                                DIAGNOSIS
                                                   │
                                                   ▼
                                             RECOMMENDATION
                                                   │
                                                   ▼
                                           FUTURE AGENT DECISION
```

| Block | Chain | What it represents |
|---|---|---|
| **ACQUISITION** | Collection → RawArtifact → Normalization | "what data we acquired" |
| **ANALYSIS** | Run → Observation → Evidence → Finding | "what analysis we ran on that data" |
| **DECISION** | Diagnosis → Recommendation | interpretation and proposed action |
| **FUTURE** | Agent → Workflow → Decision | out of scope (Phase 7) |

**Three layers that never mix (ADR-025):**
- **Source** = data provider or system (GSC, Screaming Frog, DataForSEO…). It is **not renamed** and is **not** a file.
- **Collection** = one concrete acquisition (source × capability × configuration) with coverage.
- **RawArtifact** = the acquired response, file or physical object, with a hash.

**Source → Capability (ADR-027).** Source is the provider; Capability is what can be obtained or done with it.
Example:

```text
Source: DataForSEO
Capabilities:
- SERP (serp.snapshot)
- keyword data
- search volume (search.demand)
- competitor/search intelligence (search.market_estimate)
```

A capability can have several sources (e.g. `crawl.page_inventory` ← Screaming Frog, JetOctopus, native crawler), so
the system is not coupled to a single provider.

**Observation and Metric (ADR-029):** `Observation` is the general abstraction (`measurement_kind`, `value`, `unit`,
`period`, `availability`, `provenance`); `Metric` is **kept** as a semantic or specialized concept.

**Provenance (ADR-026):** acquisition provenance (Collection → RawArtifact → normalized, with `collection_ids` and an
optional `run_id`) vs analysis provenance (Run → Observation → …, with `run_id` + `collection_ids`). Table per object
type: `COLLECTOR_ARCHITECTURE.md` §5.1.

**Storage:** append-only JSONL with revisions is kept (`id` + `revision`, `get()` / `get(revision)`); columnar storage
is deferred (ADR-032). The physical location of raw data is `collections/<collection_id>/raw/` (ADR-033,
**implemented**).
