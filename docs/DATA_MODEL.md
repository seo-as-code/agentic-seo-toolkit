# Modelo de datos

Código: `src/agentic_seo/models/`. JSON Schema de cada modelo: `docs/schemas/` (se regenera con `scripts/export_schemas.py`).

## 1. Jerarquía de bases (ADR-016)

| Base | Añade | Uso |
|---|---|---|
| `AgenticBaseModel` | `extra="forbid"`, `frozen=True`, `schema_version` | base común |
| `ValueObject` | nada (sin `id`) | se embebe o se pasa como mensaje |
| `EntityModel` | `id`, `revision` (≥ 1), `new_revision()`, `ref` | se persiste solo y se referencia por `id` |

Todas las fechas son `datetime` con zona horaria, normalizadas a UTC. Las fechas sin zona se rechazan.

## 2. Clasificación

**Entidades** (referenciadas siempre por ID, nunca anidadas: test 8b):

| Modelo | Propósito |
|---|---|
| `Project` | sitio/cliente auditado; `confidentiality` controla la publicación |
| `Run` | una **ejecución de análisis**; unidad de reproducibilidad (`config_snapshot_hash`, `code_version`). No posee raw |
| `Source` | **proveedor** de datos (quién los proporciona): `id` = slug de catálogo (`gsc`, `screaming_frog`, `dataforseo`…), `name`, `source_type` (ADR-033) |
| `Collection` | una **adquisición** concreta contra un Source: `source_id`, `capability_id`, `requested_at`, `request`, `request_fingerprint`, `status`, `started_at`, `finished_at`, `attempts[]`, `raw_artifact_ids`, `coverage`. Sin `provenance`: es el ancla de la adquisición (ADR-025, ADR-033, ADR-034, ADR-035) |
| `RawArtifact` | el **artefacto físico** adquirido: `collection_id`, `source_id`, `raw_location`, `raw_hash`, `acquired_at`, `content_type`, `size_bytes`. Vive en `collections/<collection_id>/raw/`; sin run (ADR-033) |
| `Evidence` | puntero a un dato observado/derivado (`nature`, `origin`, `locator`, `observed_value`) |
| `Metric` | valor medido con unidad, periodo, dimensiones y provenance |
| `CrawlResource` | lo que **una fuente** informó sobre **una URL** en **una adquisición**: `url` (normalizada), `url_raw`, `role`, `response` (`HttpResponseFacts`), `document_status`, `unavailable`. Inmutable, id determinista (ADR-036) |
| `HtmlDocument` | representación HTML extraída de un `CrawlResource`, **independiente del estado HTTP**: títulos, meta description, meta robots, `canonicals` (`rel=canonical`), hreflang, encabezados, `links` (`Link`). Sin métricas ni juicios (ADR-036) |
| `SearchPerformance` | fila normalizada de búsqueda (GSC) |
| `AnalyticsData` | fila agregada de analítica (GA4); nunca IDs de usuario |
| `Entity` | entidad general (entity engineering); relaciones con evidencia |
| `AIVisibilityObservation` | una respuesta de un motor de IA para una repetición de un prompt |
| `Finding` | observación técnica; **no es un diagnóstico** |
| `Diagnosis` | interpretación de findings; distingue observación, interpretación e hipótesis causal |
| `Recommendation` | ticket implementable con criterios de aceptación y plan de validación |
| `LLMCall` | traza de una llamada a un LLM (solo contrato en Fase 0) |
| `Experiment` | diseño para poner a prueba una hipótesis falsable; distinto de `Run` |
| `AuditReport` | manifiesto de referencias fijadas `id@revision` + `content_hash`; su provenance registra el paso `reporter` de ensamblado |

**Value objects:** `Period`, `Provenance`, `TransformationStep`, `ValidationPlan`, `Outcome`,
`Citation`, `EntityMention`, `EntityRelationship`, `EvidenceLink`, `ArmSpec`,
`ExperimentResult`, `StepRecord`, `PendingAction`, `ErrorRecord`, `ToolSpec`, `ToolResult`,
`RuleParams` (en `protocols.py`).

**Estado:** `WorkflowState` (mutable, `validate_assignment=True`).

**Transitorio de protocolo:** `RuleResult(findings, evidence)`, que no se persiste.

**Modelo de lectura (solo en `reports`):** `AuditReportView`.

## 2.1 Source, Collection, RawArtifact y Run (ADR-025, ADR-033, ADR-034)

> **Source** identifica quién proporciona los datos; **Collection** identifica la adquisición;
> **RawArtifact** identifica lo que se adquirió; **Run** identifica el análisis que se ejecuta
> sobre esas adquisiciones.

```text
Source (proveedor) ─1:N─ Collection (adquisición) ─1:N─ RawArtifact (collections/<collection_id>/raw/)
                                                              │ normalizer (sin run)
                                                              ▼
                                         SearchPerformance / AnalyticsData / CrawlResource / HtmlDocument …  (source_id, raw_artifact_id)
                                                              │ analyzer (dentro de un Run)
                                                              ▼
                                         Metric → Evidence → Finding  (provenance.run_id obligatorio)
```

- **Collection 1 ─ 0..N RawArtifact.** El enlace autoritativo es `RawArtifact.collection_id`;
  `Collection.raw_artifact_ids` es el listado derivado (coherencia comprobada en storage y en el
  `ReportAssembler`, no en el modelo).
- **Ciclo de vida** (`CollectionStatus`): `requested → acquiring → complete | partial | failed`;
  `requested → not_attempted`. Terminales definitivos. Cada cambio es una revisión.
- **Intentos** (`CollectionAttempt`: `attempt`, `at`, `outcome`, `message`): los reintentos no crean
  collections nuevas. `outcome` es un `AcquisitionOutcome` (`ok`, `ok_empty`, `rate_limited`, `timeout`…).
- **`request_fingerprint`** = sha256 del JSON canónico de `source_id + capability_id + request` (claves
  ordenadas; sin timestamps ni proyecto). Se calcula al crear la collection y el modelo verifica que
  coincide. `request` debe ser JSON.
- **`raw_hash`** = sha256 de los bytes guardados, tal cual (nunca de metadatos).
- **Cobertura** (`CoverageReport`, ADR-035): `expected_units` (`None` = desconocido), `obtained_units`,
  `failed_units[]` (`FailedUnit`: fallo de **transporte**), `skipped_units[]` (`SkippedUnit` + `SkipReason`:
  `robots_disallowed`, `out_of_scope`, `max_pages`, `max_depth`, `duplicate`; omisión por **política**),
  `truncated` + `truncation_reason`, `known_gaps[]`. Infraestructura genérica de adquisición, no un modelo SEO.

**Significado de los identificadores (único en todo el sistema):**

| Campo | Significa | Dónde aparece |
|---|---|---|
| `source_id` | **proveedor** (`Source.id`) | `Collection`, `RawArtifact`, `SearchPerformance`, `AnalyticsData`, `CrawlResource`, `HtmlDocument`, `AIVisibilityObservation`, `Metric`, `Evidence`; `Provenance.source_ids`; `AuditReport.source_ids`; `Entity.source_ids` |
| `collection_id` | adquisición (`Collection.id`) | `RawArtifact`; `Provenance.collection_ids`; `AuditReport.collection_ids`; `WorkflowState.available_collection_ids` |
| `raw_artifact_id` | artefacto físico (`RawArtifact.id`) | `SearchPerformance`, `AnalyticsData`, `CrawlResource` y `HtmlDocument` (el raw ancla), `AIVisibilityObservation` (obligatorio); `Evidence` (opcional); `Provenance.raw_artifact_ids`; `AuditReport.raw_artifact_ids` |
| `run_id` | ejecución de análisis (`Run.id`) | `Provenance.run_id` de objetos de análisis (`Metric`, `Evidence`, `Finding`); `Finding.run_id`; `LLMCall.run_id`; **nunca** en `RawArtifact` ni en normalizados |

## 2.2 Crawl normalizado (ADR-036)

- **URL raw** (tal como la dio la fuente) → `normalize_url` → **URL normalizada** (clave técnica de cruce).
  **URL canónica** = solo la señal `rel=canonical` (`HtmlDocument.canonicals`, `HttpResponseFacts.link_header`).
- `CrawlResource` 1 ─ 0..1 `HtmlDocument` (id derivado: `document_id_for(resource_id)`); `HtmlDocument` 1 ─ N `Link`
  (value objects, orden del documento).
- **Ausencia (`unavailable`):** sin entrada = autoritativo (`None`/`[]` = ausencia observada); `not_supported` = la
  fuente nunca lo da; `not_available` + motivo = no se puede conocer el valor completo (listas = cotas inferiores).
- **Identidad determinista:** `resource_id_for(normalizer, versión, raw ancla, localizador)`; `step_id` del normalizer
  también determinista; `executed_at` es metadato de ejecución (ADR-037).
- `LinkEdge` no es un modelo: es una estructura interna de análisis. `Page` ya no existe (concepto reservado).

## 3. Cadena Finding → Diagnosis → Recommendation

```text
Evidence ──< Finding.evidence_ids
Finding  ──< Diagnosis.supporting_finding_ids     (+ Diagnosis.evidence: EvidenceLink con polaridad)
Diagnosis ─< Recommendation.supporting_diagnosis_ids
Experiment ─< Diagnosis.experiment_ids, Evidence.experiment_id, ValidationPlan.experiment_id
```

## 4. Taxonomías (`models/enums.py`)

`SourceType`, `FindingCategory`, `Severity`, `Priority` (p0–p3), `Effort` (xs–xl),
`ProducerType` (origen; incluye `reporter`, ADR-023), `EvidenceNature` (naturaleza), `EvidencePolarity`,
`ConfidenceMethod`, `CausalClaimLevel`, `ExperimentDesign`, `ExperimentStatus`,
`RecommendationStatus`, `CollectionStatus`, `AcquisitionOutcome` (ADR-028, ADR-034), `SkipReason` (ADR-035), `CrawlRole`, `DocumentStatus`, `RenderMode`, `Unavailability` y `UnavailableReason` (ADR-036). Son cerradas: ampliarlas requiere un ADR.

- **Idioma:** formato ISO 639-1 (`^[a-z]{2}$`).
- **País:** texto libre, porque GSC usa códigos alfa-3.

**Catálogo de códigos de finding:** `catalog/finding_codes.yaml`.
`SEARCH.CTR_BELOW_EXPECTED` (implementado) + 4 ejemplos documentados. El catálogo lo
aplican las reglas (`catalog.get_code`), no el modelo `Finding`.

## 5. Semántica de `confidence` (ADR-013)

`confidence ∈ [0,1]` va siempre con `confidence_method` y `confidence_basis`.
**No es una probabilidad de verdad** (salvo `calibrated`, no permitido en Fase 0). No se
comparan ni promedian confidences de objetos distintos.

| Objeto | Mide | No mide |
|---|---|---|
| `Finding` | fiabilidad de la observación | importancia ni causa |
| `Diagnosis` | fuerza del soporte de la evidencia | probabilidad de que la causa sea cierta |
| `Recommendation` | si la intervención aborda el diagnóstico | probabilidad de lograr el impacto |
| `ExperimentResult` | solo con `confidence_method == statistical` | — |

Validadores:
- `deterministic` solo en `Finding` producido por una regla;
- `llm_self_reported` nunca es válido como método (el valor que declara un LLM se guarda en `metadata`);
- `calibrated` prohibido en Fase 0;
- `Diagnosis.confidence == 1.0` solo con `confirmed_cause`.

## 6. Evidencia: naturaleza frente a origen (ADR-014)

- `nature` ∈ {observational, experimental, derived}: qué tipo de conocimiento es.
- `origin` ∈ {collector, normalizer, analyzer, rule, human}: quién lo produjo. `llm`, `agent` y `reporter` se rechazan.
- La evidencia experimental exige `experiment_id`.
- La polaridad (`supports` / `contradicts` / `neutral`) vive en `EvidenceLink`, porque la
  misma evidencia puede apoyar un diagnóstico y contradecir otro. Es el mismo vocabulario
  que `EvidenceAnnotation` de `ai-search-diagnostic-lab`.

## 7. Validadores por nivel (ADR-020)

| Regla | Dónde |
|---|---|
| `clicks ≤ impressions`, `ctr ≈ clicks/impressions` (tolerancia 0.01, sobrescribible con `context`) | `SearchPerformance` |
| `confirmed_cause` exige `experiment_ids` + un `EvidenceLink` `supports` | `Diagnosis` |
| evidencia en contra → `alternative_hypotheses` no vacío | `Diagnosis` |
| `result` solo si el experimento está `completed` o `inconclusive` | `Experiment` |
| `finished_at` obligatorio si `Run` está `completed` o `failed` | `Run` |
| `Source.id` es un slug de catálogo (`^[a-z][a-z0-9_]*$`) | `Source` |
| `RawArtifact`: provenance sin `run_id` e incluye su `collection_id` | `RawArtifact` |
| `Collection`: `request_fingerprint` coincide con su request; intentos numerados 1..n; `started_at`/`finished_at`/intentos coherentes con `status`; `complete` termina en intento `ok`/`ok_empty`, `failed` no; orden temporal | `Collection` |
| transición legal entre revisiones; identidad de la adquisición inmutable; intentos y raws solo se añaden | `check_collection_revision` (lo aplica el storage) |
| revisión 1 = `requested`; proyecto de la collection = el del repositorio; raws listados pertenecen a la collection | `FilesystemRepository.put` |
| `RawArtifact`: collection existente en el proyecto y `acquiring`; mismo `source_id`; fichero bajo su `raw/` con hash y tamaño correctos; inmutable | `FilesystemRepository.put` |
| un `RawArtifact` del manifiesto está listado por su collection si esta está en estado terminal | `ReportAssembler` |
| `CoverageReport`: `truncated` ⇔ `truncation_reason`; `FailedUnit.outcome` no exitoso; una collection `complete` no está truncada ni tiene unidades fallidas; `requested`/`not_attempted` sin cobertura | `CoverageReport`, `FailedUnit`, `Collection` |
| datos de adquisición sin `run_id` en provenance | `SearchPerformance`, `AnalyticsData` |
| objetos de análisis con `provenance.run_id` obligatorio (`Finding`: igual a `Finding.run_id`) | `Metric`, `Evidence`, `Finding` |
| `preregistered_at` < `started_at` de los runs de tratamiento | `ReportAssembler` |
| `Evidence.experiment_id` existe | `ReportAssembler` |
| `confirmed_cause`: experimento `completed` + evidencia experimental que apoya | `ReportAssembler` |
| integridad referencial del informe + `content_hash` | `ReportAssembler` |
| linaje de adquisición: proveedores, collections y raw artifacts citados por los objetos de análisis están en el manifiesto; `RawArtifact.source_id` = el de su collection | `ReportAssembler` |
