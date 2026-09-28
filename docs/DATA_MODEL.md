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
| `Run` | una ejecución; unidad de reproducibilidad (`config_snapshot_hash`, `code_version`) |
| `Source` | dato raw de una fuente dentro de un run (`raw_location`, `raw_hash`) |
| `Evidence` | puntero a un dato observado/derivado (`nature`, `origin`, `locator`, `observed_value`) |
| `Metric` | valor medido con unidad, periodo, dimensiones y provenance |
| `Page` | snapshot de una URL en un momento dado |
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
`RecommendationStatus`. Son cerradas: ampliarlas requiere un ADR.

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
| `preregistered_at` < `started_at` de los runs de tratamiento | `ReportAssembler` |
| `Evidence.experiment_id` existe | `ReportAssembler` |
| `confirmed_cause`: experimento `completed` + evidencia experimental que apoya | `ReportAssembler` |
| integridad referencial del informe + `content_hash` | `ReportAssembler` |
