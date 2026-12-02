# Data model

> English translation of [`DATA_MODEL.md`](DATA_MODEL.md). The Spanish version is the reference; if they differ, the
> Spanish one prevails.

Code: `src/agentic_seo/models/`. JSON Schema of every model: `docs/schemas/` (regenerated with
`scripts/export_schemas.py`).

## 1. Base hierarchy (ADR-016)

| Base | Adds | Use |
|---|---|---|
| `AgenticBaseModel` | `extra="forbid"`, `frozen=True`, `schema_version` | common base |
| `ValueObject` | nothing (no `id`) | embedded or passed as a message |
| `EntityModel` | `id`, `revision` (≥ 1), `new_revision()`, `ref` | persisted on its own and referenced by `id` |

All dates are timezone-aware `datetime` values normalized to UTC. Naive dates are rejected.

## 2. Classification

**Entities** (always referenced by ID, never nested: test 8b):

| Model | Purpose |
|---|---|
| `Project` | the audited site/client; `confidentiality` controls publication |
| `Run` | one **analysis execution**; the unit of reproducibility (`config_snapshot_hash`, `code_version`). It owns no raw data |
| `Source` | data **provider** (who provides the data): `id` = catalogue slug (`gsc`, `screaming_frog`, `dataforseo`…), `name`, `source_type` (ADR-033) |
| `Collection` | one concrete **acquisition** against a Source: `source_id`, `capability_id`, `requested_at`, `request`, `request_fingerprint`, `status`, `started_at`, `finished_at`, `attempts[]`, `raw_artifact_ids`, `coverage`. No `provenance`: it is the anchor of the acquisition (ADR-025, ADR-033, ADR-034, ADR-035) |
| `RawArtifact` | the acquired **physical artifact**: `collection_id`, `source_id`, `raw_location`, `raw_hash`, `acquired_at`, `content_type`, `size_bytes`. Lives in `collections/<collection_id>/raw/`; no run (ADR-033) |
| `Evidence` | pointer to an observed/derived datum (`nature`, `origin`, `locator`, `observed_value`) |
| `Metric` | measured value with unit, period, dimensions and provenance |
| `CrawlResource` | what **one source** reported about **one URL** in **one acquisition**: `url` (normalized), `url_raw`, `role`, `response` (`HttpResponseFacts`), `document_status`, `unavailable`. Immutable, deterministic id (ADR-036) |
| `HtmlDocument` | HTML representation extracted from a `CrawlResource`, **independent of the HTTP status**: titles, meta description, meta robots, `canonicals` (`rel=canonical`), hreflang, headings, `links` (`Link`). No metrics or judgements (ADR-036) |
| `SearchPerformance` | normalized search row (GSC) |
| `AnalyticsData` | aggregated analytics row (GA4); never user IDs |
| `Entity` | general entity (entity engineering); relationships with evidence |
| `AIVisibilityObservation` | one response of an AI engine to one repetition of a prompt |
| `Finding` | technical observation; **not a diagnosis** |
| `Diagnosis` | interpretation of findings; separates observation, interpretation and causal hypothesis |
| `Recommendation` | implementable ticket with acceptance criteria and a validation plan |
| `LLMCall` | trace of a call to an LLM (contract only in Phase 0) |
| `Experiment` | design to test a falsifiable hypothesis; distinct from `Run` |
| `AuditReport` | manifest of pinned references `id@revision` + `content_hash`; its provenance records the `reporter` assembly step |

**Value objects:** `Period`, `Provenance`, `TransformationStep`, `ValidationPlan`, `Outcome`, `Citation`,
`EntityMention`, `EntityRelationship`, `EvidenceLink`, `ArmSpec`, `ExperimentResult`, `StepRecord`, `PendingAction`,
`ErrorRecord`, `ToolSpec`, `ToolResult`, `RuleParams` (in `protocols.py`).

**State:** `WorkflowState` (mutable, `validate_assignment=True`).

**Protocol transient:** `RuleResult(findings, evidence)`, which is not persisted.

**Read model (only in `reports`):** `AuditReportView`.

## 2.1 Source, Collection, RawArtifact and Run (ADR-025, ADR-033, ADR-034)

> **Source** identifies who provides the data; **Collection** identifies the acquisition; **RawArtifact** identifies
> what was acquired; **Run** identifies the analysis executed on those acquisitions.

```text
Source (provider) ─1:N─ Collection (acquisition) ─1:N─ RawArtifact (collections/<collection_id>/raw/)
                                                              │ normalizer (no run)
                                                              ▼
                                         SearchPerformance / AnalyticsData / CrawlResource / HtmlDocument …  (source_id, raw_artifact_id)
                                                              │ analyzer (inside a Run)
                                                              ▼
                                         Metric → Evidence → Finding  (provenance.run_id mandatory)
```

- **Collection 1 ─ 0..N RawArtifact.** The authoritative link is `RawArtifact.collection_id`;
  `Collection.raw_artifact_ids` is the derived listing (consistency is checked in storage and in the
  `ReportAssembler`, not in the model).
- **Lifecycle** (`CollectionStatus`): `requested → acquiring → complete | partial | failed`;
  `requested → not_attempted`. Terminal states are final. Every change is a revision.
- **Attempts** (`CollectionAttempt`: `attempt`, `at`, `outcome`, `message`): retries do not create new collections.
  `outcome` is an `AcquisitionOutcome` (`ok`, `ok_empty`, `rate_limited`, `timeout`…).
- **`request_fingerprint`** = sha256 of the canonical JSON of `source_id + capability_id + request` (sorted keys; no
  timestamps or project). It is computed when the collection is created and the model checks that it matches.
  `request` must be JSON. *(Since SPEC-PIPE-001 layer L0, the collection `mode` is also part of the fingerprint.)*
- **`raw_hash`** = sha256 of the stored bytes, as they are (never of metadata).
- **Coverage** (`CoverageReport`, ADR-035): `expected_units` (`None` = unknown), `obtained_units`, `failed_units[]`
  (`FailedUnit`: **transport** failure), `skipped_units[]` (`SkippedUnit` + `SkipReason`: `robots_disallowed`,
  `out_of_scope`, `max_pages`, `max_depth`, `duplicate`; skipped by **policy**), `truncated` + `truncation_reason`,
  `known_gaps[]`. Generic acquisition infrastructure, not an SEO model.

**Meaning of identifiers (unique across the whole system):**

| Field | Means | Where it appears |
|---|---|---|
| `source_id` | **provider** (`Source.id`) | `Collection`, `RawArtifact`, `SearchPerformance`, `AnalyticsData`, `CrawlResource`, `HtmlDocument`, `AIVisibilityObservation`, `Metric`, `Evidence`; `Provenance.source_ids`; `AuditReport.source_ids`; `Entity.source_ids` |
| `collection_id` | acquisition (`Collection.id`) | `RawArtifact`; `Provenance.collection_ids`; `AuditReport.collection_ids`; `WorkflowState.available_collection_ids` |
| `raw_artifact_id` | physical artifact (`RawArtifact.id`) | `SearchPerformance`, `AnalyticsData`, `CrawlResource` and `HtmlDocument` (the anchor raw), `AIVisibilityObservation` (mandatory); `Evidence` (optional); `Provenance.raw_artifact_ids`; `AuditReport.raw_artifact_ids` |
| `run_id` | analysis execution (`Run.id`) | `Provenance.run_id` of analysis objects (`Metric`, `Evidence`, `Finding`); `Finding.run_id`; `LLMCall.run_id`; **never** on `RawArtifact` or normalized objects |

## 2.2 Normalized crawl (ADR-036)

- **Raw URL** (as the source gave it) → `normalize_url` → **normalized URL** (technical join key). **Canonical URL** =
  only the `rel=canonical` signal (`HtmlDocument.canonicals`, `HttpResponseFacts.link_header`).
- `CrawlResource` 1 ─ 0..1 `HtmlDocument` (derived id: `document_id_for(resource_id)`); `HtmlDocument` 1 ─ N `Link`
  (value objects, document order).
- **Absence (`unavailable`):** no entry = authoritative (`None`/`[]` = observed absence); `not_supported` = the source
  never provides it; `not_available` + reason = the full value cannot be known (lists are lower bounds).
- **Deterministic identity:** `resource_id_for(normalizer, version, anchor raw, locator)`; the normalizer's `step_id`
  is deterministic too; `executed_at` is execution metadata (ADR-037).
- `LinkEdge` is not a model: it is an internal analysis structure. `Page` no longer exists (reserved concept).

## 3. Finding → Diagnosis → Recommendation chain

```text
Evidence ──< Finding.evidence_ids
Finding  ──< Diagnosis.supporting_finding_ids     (+ Diagnosis.evidence: EvidenceLink with polarity)
Diagnosis ─< Recommendation.supporting_diagnosis_ids
Experiment ─< Diagnosis.experiment_ids, Evidence.experiment_id, ValidationPlan.experiment_id
```

## 4. Taxonomies (`models/enums.py`)

`SourceType`, `FindingCategory`, `Severity`, `Priority` (p0–p3), `Effort` (xs–xl), `ProducerType` (origin; includes
`reporter`, ADR-023), `EvidenceNature` (nature), `EvidencePolarity`, `ConfidenceMethod`, `CausalClaimLevel`,
`ExperimentDesign`, `ExperimentStatus`, `RecommendationStatus`, `CollectionStatus`, `AcquisitionOutcome` (ADR-028,
ADR-034), `SkipReason` (ADR-035), `CrawlRole`, `DocumentStatus`, `RenderMode`, `Unavailability` and
`UnavailableReason` (ADR-036). They are closed: extending them requires an ADR.

- **Language:** ISO 639-1 format (`^[a-z]{2}$`).
- **Country:** free text, because GSC uses alpha-3 codes.

**Finding code catalogue:** `catalog/finding_codes.yaml`. `SEARCH.CTR_BELOW_EXPECTED` (implemented) + 4 documented
examples. The catalogue is applied by the rules (`catalog.get_code`), not by the `Finding` model.

## 5. Semantics of `confidence` (ADR-013)

`confidence ∈ [0,1]` always comes with `confidence_method` and `confidence_basis`. **It is not a probability of
truth** (except `calibrated`, not allowed in Phase 0). Confidences of different objects are never compared or averaged.

| Object | Measures | Does not measure |
|---|---|---|
| `Finding` | reliability of the observation | importance or cause |
| `Diagnosis` | strength of the evidential support | probability that the cause is true |
| `Recommendation` | whether the intervention addresses the diagnosis | probability of achieving the impact |
| `ExperimentResult` | only with `confidence_method == statistical` | — |

Validators:
- `deterministic` only on a `Finding` produced by a rule;
- `llm_self_reported` is never a valid method (the value an LLM declares is stored in `metadata`);
- `calibrated` forbidden in Phase 0;
- `Diagnosis.confidence == 1.0` only with `confirmed_cause`.

## 6. Evidence: nature vs origin (ADR-014)

- `nature` ∈ {observational, experimental, derived}: what kind of knowledge it is.
- `origin` ∈ {collector, normalizer, analyzer, rule, human}: who produced it. `llm`, `agent` and `reporter` are
  rejected.
- Experimental evidence requires an `experiment_id`.
- Polarity (`supports` / `contradicts` / `neutral`) lives in `EvidenceLink`, because the same evidence can support
  one diagnosis and contradict another. It is the same vocabulary as `EvidenceAnnotation` in the AI Search
  Diagnostic Lab.

## 7. Validators per level (ADR-020)

| Rule | Where |
|---|---|
| `clicks ≤ impressions`, `ctr ≈ clicks/impressions` (tolerance 0.01, overridable with `context`) | `SearchPerformance` |
| `confirmed_cause` requires `experiment_ids` + a `supports` `EvidenceLink` | `Diagnosis` |
| contradicting evidence → non-empty `alternative_hypotheses` | `Diagnosis` |
| `result` only if the experiment is `completed` or `inconclusive` | `Experiment` |
| `finished_at` mandatory if the `Run` is `completed` or `failed` | `Run` |
| `Source.id` is a catalogue slug (`^[a-z][a-z0-9_]*$`) | `Source` |
| `RawArtifact`: provenance without `run_id` and including its `collection_id` | `RawArtifact` |
| `Collection`: `request_fingerprint` matches its request; attempts numbered 1..n; `started_at`/`finished_at`/attempts consistent with `status`; `complete` ends with an `ok`/`ok_empty` attempt, `failed` does not; time order | `Collection` |
| legal transition between revisions; acquisition identity immutable; attempts and raws only appended | `check_collection_revision` (applied by storage) |
| revision 1 = `requested`; collection project = repository project; listed raws belong to the collection | `FilesystemRepository.put` |
| `RawArtifact`: existing collection in the project and `acquiring`; same `source_id`; file under its `raw/` with correct hash and size; immutable | `FilesystemRepository.put` |
| a `RawArtifact` in the manifest is listed by its collection if the collection is terminal | `ReportAssembler` |
| `CoverageReport`: `truncated` ⇔ `truncation_reason`; `FailedUnit.outcome` not successful; a `complete` collection is neither truncated nor has failed units; `requested`/`not_attempted` without coverage | `CoverageReport`, `FailedUnit`, `Collection` |
| acquisition data without `run_id` in provenance | `SearchPerformance`, `AnalyticsData` |
| analysis objects with mandatory `provenance.run_id` (`Finding`: equal to `Finding.run_id`) | `Metric`, `Evidence`, `Finding` |
| `preregistered_at` < `started_at` of the treatment runs | `ReportAssembler` |
| `Evidence.experiment_id` exists | `ReportAssembler` |
| `confirmed_cause`: `completed` experiment + supporting experimental evidence | `ReportAssembler` |
| report referential integrity + `content_hash` | `ReportAssembler` |
| acquisition lineage: providers, collections and raw artifacts cited by analysis objects are in the manifest; `RawArtifact.source_id` = that of its collection | `ReportAssembler` |
