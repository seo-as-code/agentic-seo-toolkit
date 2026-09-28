# Arquitectura

## 1. Principio: separar capas

```text
RAW → NORMALIZED → ANALYSIS → RULES → FINDINGS → LLM INTERPRETATION → DIAGNOSIS → RECOMMENDATION → AGENT DECISION
```

- Un LLM **no** sustituye una regla determinista cuando el problema se resuelve de forma determinista (ADR-006).
- **Analyzers** calculan métricas; **no emiten juicios**.
- **Rules** comparan métricas con umbrales de configuración y emiten `Evidence` + `Finding`.
- **Interpreters** (futuro) consumen findings + evidencia y producen borradores de
  `Diagnosis`, siempre con un `LLMCall`. Un LLM nunca produce `Evidence` (ADR-014).

## 2. Responsabilidades por capa

| Capa | Entrada → salida | Prohibido |
|---|---|---|
| `sources/` | descriptores de proveedores (`Source` = quién proporciona los datos) | lógica de extracción |
| `collectors/` | una `Collection` (adquisición) → `RawArtifact`s inmutables | transformar, diagnosticar |
| `normalizers/` | `RawArtifact` → entidades normalizadas (`SearchPerformance`…), sin run | juicios, umbrales |
| `analyzers/` | entidades normalizadas → `Metric` (dentro de un `Run`) | emitir findings |
| `rules/` | `Metric` + `RuleParams` → `RuleResult(findings, evidence)` | LLM, leer `settings` |
| `interpreters/` | `Finding` + `Evidence` → `Diagnosis` (borrador) | crear `Evidence` |
| `agents/` | `WorkflowState` → elegir `ToolSpec` → evaluar `ToolResult` | (Fase 0: vacío) |
| `workflows/` | procesos completos (Discovery → Technical → Content → Entity → GEO → Diagnosis → Recommendations) | (Fase 0: vacío) |
| `storage/` | persistencia de entidades (revisiones), raw y estado | lógica de negocio |
| `reports/` | `AuditReport` → `AuditReportView` → formato | recalcular análisis |

`protocols.py` define las firmas. Las implementaciones cumplen por estructura (duck typing), no por herencia.

## 3. Contratos de dependencias (verificados)

`.importlinter` define 6 contratos que `lint-imports` (ejecutado desde la raíz del repo) y `tests/test_architecture.py` comprueban:

1. `models` no importa ningún otro subpaquete de `agentic_seo`.
2. Capas del pipeline, de arriba abajo: `reports`, `interpreters`, `rules`, `analyzers`,
   `normalizers`, `collectors`. Ninguna capa importa a una capa posterior del flujo.
3. Nadie importa `agents` ni `workflows`.
4. `collectors`, `normalizers`, `analyzers` y `rules` no importan librerías de LLM
   (`openai`, `anthropic`, `langchain`, `langchain_core`, `langgraph`, `litellm`, `vertexai`).
5. `normalizers`, `analyzers` y `rules` no importan ningún SDK de Google: solo los collectors
   llaman a APIs de Google (ADR-024).
6. Contrato propio `forbidden_external_submodules` (`tools/import_contracts.py`): las cuatro
   capas deterministas no importan `google.genai`, `google.generativeai`,
   `google.ai.generativelanguage`, `google.cloud.aiplatform` ni `vertexai`. Los clientes de
   GSC/GA4 (`google.oauth2`, `google.analytics.*`, `googleapiclient`) siguen permitidos en
   collectors (ADR-024).

`protocols.py` importa `AuditReportView` solo bajo `TYPE_CHECKING` (spec §33.1), así que no
hay ciclo en tiempo de ejecución entre `protocols` y `reports`.

## 4. Flujo del vertical slice

```text
tests/fixtures/gsc_sample.csv (sintético, 20 filas)
  → Source "fixture" (proveedor) + Collection (adquisición, capability search.performance)
  → FilesystemRepository.ingest_file   → RawArtifact en collections/<collection_id>/raw/ [collector "fixture"]
  → GscCsvNormalizer.normalize         → 20 SearchPerformance [normalizer]
  → SearchCtrAnalyzer.analyze(run)     → 8 Metric         [analyzer; primer objeto con run_id]
  → CtrOpportunityRule.evaluate        → 4 Evidence + 2 Finding [rule]
  → Run revisión 2 (status=completed)
  → Diagnosis + Recommendation (a mano, en el test)
  → build_audit_report                 → AuditReport (refs fijadas + content_hash + paso reporter)
  → ReportAssembler.assemble           → AuditReportView (+ lineage inverso)
  → JsonReporter.render                → <output_path>/<project_id>/<report_id>.json
```

## 5. Provenance (ADR-005, ADR-018, ADR-026, ADR-033)

La trazabilidad es un **modelo**, no una convención de logs. Cada capa construye el
`Provenance` de sus salidas como la unión de los `Provenance` de sus entradas más su
propio `TransformationStep` (`compose_provenance`). En el slice:

```text
RawArtifact.provenance       = [ingest]                          run_id = None (adquisición)
SearchPerformance.provenance = [ingest, normalize]               run_id = None (adquisición)
Metric.provenance            = [ingest, normalize, analyze]      run_id = <run> (análisis)
Evidence/Finding.provenance  = [ingest, normalize, analyze, rule] run_id = <run> (análisis)
```

Cada `Provenance` lleva `source_ids` (proveedores), `collection_ids` (adquisiciones),
`raw_artifact_ids` (artefactos físicos), `run_id` (solo en objetos de análisis) y `steps`.
**`source_id` significa siempre el proveedor** (`Source.id`); el raw concreto es
`raw_artifact_id` y la adquisición, `collection_id` (ADR-033). Traza:
`source_id → collection_id → raw_artifact_id`.

| Pregunta | Dónde se responde |
|---|---|
| ¿De dónde salió este dato? | `provenance.raw_artifact_ids` → `RawArtifact.raw_location` + `raw_hash` → `collection_id` → `Collection.source_id` → `Source` (proveedor) |
| ¿Qué herramienta lo produjo? | `TransformationStep.producer_id` / `producer_version` |
| ¿Cuándo se obtuvo? | `RawArtifact.acquired_at`, `Collection.requested_at`, `TransformationStep.executed_at` |
| ¿Qué transformación sufrió? | `Provenance.steps` (en orden) |
| ¿Qué regla lo utilizó? | `Finding.rule_id` / `rule_version`; umbrales en `steps[-1].parameters` |
| ¿Qué diagnóstico lo utilizó? | `Diagnosis.supporting_finding_ids`, `Diagnosis.evidence` |
| ¿Qué recomendación depende de él? | `Recommendation.supporting_diagnosis_ids`; índice inverso `AuditReportView.lineage` |

Los logs (`agentic_seo.logging`) son para depurar. Nunca se reconstruye el lineage parseando logs.

## 6. Estado y almacenamiento (ADR-009, ADR-019, ADR-022, ADR-033)

```text
<storage.path>/<project_id>/
├── objects/<ModelName>/<id>.jsonl          una línea por revisión, append-only
├── collections/<collection_id>/raw/        RAW de la adquisición: <sha256><ext>, inmutable
└── runs/<run_id>/state.json                WorkflowState del análisis (sin raw)
```

- El raw pertenece a la **Collection**, nunca al Run: una collection alimenta varios runs sin duplicar el raw.

- Las entidades son inmutables. Un cambio de estado crea una **revisión nueva** con el mismo `id`.
- `put` rechaza revisiones fuera de secuencia; `get` devuelve la última o la pedida.
- `AuditReport` fija `"<id>@<revision>"`: un informe se reproduce exactamente aunque las
  entidades evolucionen. `content_hash` detecta objetos alterados en disco.
- `WorkflowState` es el estado (mutable, serializable) que usarán los futuros workflows y
  agentes. Es independiente del framework de orquestación.

## 7. Cómo se incorporarán las capacidades existentes

```text
capacidad existente → adapter (Collector y/o Normalizer) → contrato interno
script GSC existente → GscCollector + normalizer → SearchPerformance
```

Ver `REUSE_INVENTORY.md`. Antes de implementar algo nuevo: buscar, evaluar reutilización,
decidir adapter/refactor, y solo después escribir código.

## 8. Arquitectura objetivo aprobada en la Fase 1A (implementación parcial)

> Las secciones 1–7 describen lo **implementado** (Fase 0 + ADR-033). Esta sección describe el
> **objetivo aprobado** en el cierre de la Fase 1A (ADR-025 a ADR-031; ADR-032 diferida). Se
> implementa a partir de la Fase 1B.1. Detalle en `COLLECTOR_ARCHITECTURE.md`.
>
> **Ya implementado (ADR-033):** `Source` como proveedor, `Collection` mínima, `RawArtifact`, raw en
> `collections/<collection_id>/raw/` y provenance de adquisición frente a análisis. **Pendiente (1B.1):** estado y
> cobertura de `Collection`, `Run.consumed_collection_ids`, catálogos y collectors.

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

| Bloque | Cadena | Qué representa |
|---|---|---|
| **ACQUISITION** | Collection → RawArtifact → Normalization | "qué datos adquirimos" |
| **ANALYSIS** | Run → Observation → Evidence → Finding | "qué análisis ejecutamos sobre esos datos" |
| **DECISION** | Diagnosis → Recommendation | interpretación y acción propuesta |
| **FUTURE** | Agent → Workflow → Decision | fuera de alcance (Fase 7) |

**Tres capas que no se mezclan (ADR-025):**
- **Source** = proveedor o sistema de datos (GSC, Screaming Frog, DataForSEO…). **No se renombra** y **no** es un fichero.
- **Collection** = una adquisición concreta (fuente × capability × configuración) con cobertura.
- **RawArtifact** = la respuesta, fichero u objeto físico adquirido, con hash.

**Source → Capability (ADR-027).** Source es el proveedor; Capability es lo que se puede
obtener o hacer con él. Ejemplo:

```text
Source: DataForSEO
Capabilities:
- SERP (serp.snapshot)
- keyword data
- search volume (search.demand)
- competitor/search intelligence (search.market_estimate)
```

Una capability puede tener varias fuentes (p. ej. `crawl.page_inventory` ← Screaming Frog,
JetOctopus, native crawler), así que el sistema no queda acoplado a un único proveedor.

**Observation y Metric (ADR-029):** `Observation` es la abstracción general
(`measurement_kind`, `value`, `unit`, `period`, `availability`, `provenance`); `Metric` se
**conserva** como concepto semántico o especializado.

**Provenance (ADR-026):** provenance de adquisición (Collection → RawArtifact → normalizado,
con `collection_ids` y `run_id` opcional) frente a provenance de análisis (Run → Observation
→ …, con `run_id` + `collection_ids`). Tabla por tipo de objeto: `COLLECTOR_ARCHITECTURE.md` §5.1.

**Storage:** se mantiene JSONL append-only con revisiones (`id` + `revision`, `get()` /
`get(revision)`); el almacenamiento columnar está diferido (ADR-032). La ubicación física del
raw es `collections/<collection_id>/raw/` (ADR-033, **implementado**).
