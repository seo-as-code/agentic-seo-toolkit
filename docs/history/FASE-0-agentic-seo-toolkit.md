# FASE 0 — ARQUITECTURA BASE · Agentic SEO Toolkit (v3.1)

> **v3.1** (respecto a v3, resolución de 7 contradicciones de contrato detectadas antes de
> implementar; aprobadas explícitamente):
> 1. Jerarquía de bases: `AgenticBaseModel` (config + `schema_version`), `ValueObject`
>    (sin `id`), `EntityModel` (+ `id` + `revision`) (§5, ADR-016).
> 2. `Rule.evaluate` devuelve `RuleResult(findings, evidence)`; `RuleParams` definido y
>    cargado desde `rules.<rule_id>` (§16, ADR-017).
> 3. `SearchPerformance`, `AnalyticsData` y `Metric` son entidades con `provenance`; cada
>    capa compone el `Provenance` de sus entradas + su propio paso (§8, §9, ADR-018).
> 4. Revisiones de entidades: cambio de estado = nueva revisión con el mismo `id`;
>    storage append-only conserva todas; `AuditReport` fija `id@revision`; se elimina
>    `Run.source_ids` (§5.1, §7.2, §15, ADR-019).
> 5. Validadores de `Experiment` que requieren resolución se ejecutan en el
>    `ReportAssembler`; el modelo solo valida lo local (§13.1, ADR-020).
> 6. `AuditReport.evidence_ids`; `content_hash` cubre todos los objetos referenciados (§15, ADR-021).
> 7. Layout de storage: `objects/<Model>/<id>.jsonl` para todas las entidades,
>    `runs/<run_id>/raw/` para raw, informe renderizado en `reporting.output_path` (§19, ADR-022).
> + Detalles de implementación fijados en §33.

> **v2** (respecto a v1): paquete importable bajo `src/`, inventario completo de proyectos
> (incluye `ai-search-diagnostic-lab` y `geo-visibility-toolkit`), provenance modelado (no
> solo documentado), modelos `Project`/`Run`/`Evidence`/`Metric`/`LLMCall`/`ToolSpec`,
> protocolos de capa explícitos, taxonomías cerradas, separación de capas verificada con
> `import-linter`, ciclo de vida de recomendaciones y un *vertical slice* offline como
> criterio de aceptación.
>
> **v3** (respecto a v2, tras revisión externa):
> 1. Política única de referencias: entidades por ID, value objects embebidos.
>    `AuditReport` solo contiene IDs; un `ReportAssembler` resuelve las relaciones (§5, §15).
> 2. Semántica estricta de `confidence`: no es probabilidad de verdad; significado distinto
>    por tipo de objeto y `confidence_method` obligatorio (§6.1).
> 3. Evidencia separada en dos ejes: naturaleza epistemológica (`EvidenceNature`) y origen
>    (`ProducerType`). Se elimina `llm_generated` como "tipo de evidencia" (§6, §8).
> 4. Nuevo contrato `Experiment` (solo modelo), distinto de `Run`, enlazable desde la
>    validación de recomendaciones (§13.1).
>
> **Estas decisiones son cerradas. No reinterpretarlas durante la implementación;** si
> algo no encaja, detenerse y reportarlo en el informe final (§32.G) en lugar de improvisar.

---

## 0. Contexto

Estamos construyendo una nueva capa de arquitectura para evolucionar varios proyectos
SEO/GEO existentes hacia un sistema agentic, modular, auditable y reproducible.

Objetivo final del sistema:

1. descubrir información;
2. recopilar datos;
3. normalizar datos;
4. analizar señales SEO/GEO;
5. diagnosticar problemas;
6. decidir qué acción ejecutar a continuación;
7. ejecutar herramientas;
8. evaluar resultados;
9. generar recomendaciones **implementables (tickets con criterios de aceptación)**;
10. producir una auditoría completa y trazable;
11. **re-medir tras la implementación y cerrar el ciclo** (medir → priorizar → implementar → re-medir).

**IMPORTANTE:** la Fase 0 NO implementa agentes autónomos, LangGraph, LangChain ni
workflows dinámicos. La prioridad es una arquitectura sólida y **contratos validados con
datos de ejemplo** sobre los que añadir comportamiento agentic más adelante.

---

## 1. Ubicación, nombre y repositorio

```text
parent-workspace/
└── agentic-seo-toolkit/          ← carpeta del proyecto (kebab-case, sin espacios)
    └── src/agentic_seo/          ← único paquete Python importable
```

- **Nombre de carpeta:** `agentic-seo-toolkit`. Nombre de producto en README y docs:
  "Agentic SEO Toolkit". No usar espacios en rutas: rompen `pyproject`, imports, CI y
  scripts de shell.
- **Paquete:** `agentic_seo`. Todos los imports son absolutos: `from agentic_seo.models.finding import Finding`.
  Prohibido crear paquetes de primer nivel genéricos (`models`, `config`, `reports`) que
  colisionan con `parent-workspace/config`, `parent-workspace/reports` y `ai-search-diagnostic-lab/src/config`.
- **Repositorio:** repo git propio (`git init` dentro de la carpeta), igual que
  `ai-seo-toolkit`, `programmatic-seo`, `geo-visibility-toolkit` y `ai-search-diagnostic-lab`.
  No añadirlo al repo padre `SEO-as-Code-Toolkit`. No hacer push ni crear remoto en Fase 0.
- **No modificar, mover ni sobrescribir** ningún proyecto existente. Son fuentes de
  capacidades de solo lectura en esta fase.

---

## 2. Objetivo de la Fase 0

Crear la estructura inicial y definir sus contratos fundamentales:

- arquitectura y separación de responsabilidades (verificada automáticamente);
- modelos de datos tipados y versionados;
- provenance/lineage como modelo, no solo como principio;
- protocolos (interfaces) de cada capa;
- taxonomías cerradas (severidad, confianza, prioridad, categorías, catálogo de códigos);
- configuración centralizada multi-proyecto;
- logging estructurado;
- estrategia de almacenamiento decidida y documentada;
- tests + linters + type checker;
- documentación y ADRs;
- **un vertical slice offline** que demuestre que los contratos encajan de extremo a extremo.

Debe quedar preparada para incorporar después: GSC, GA4, CrUX, Screaming Frog,
Google/SERP, DataForSEO, Web Search, APIs de LLM, análisis SEO, GEO, entidades,
contenido, citaciones, diagnóstico y generación de acciones.

---

## 3. Principio arquitectónico principal

Separar estrictamente:

```text
RAW DATA (inmutable)
   ↓
NORMALIZED DATA
   ↓
ANALYSIS (métricas / features)
   ↓
RULES (deterministas, umbrales en config)
   ↓
FINDINGS
   ↓
LLM INTERPRETATION (opcional, trazada)
   ↓
DIAGNOSIS
   ↓
RECOMMENDATION
   ↓
AGENT DECISION (futuro)
```

- Un LLM **no** sustituye una regla determinista cuando el problema se resuelve de forma determinista.
- **Analyzers** calculan métricas y features sobre datos normalizados; **no emiten juicios**.
- **Rules** evalúan features contra umbrales y emiten `Finding`s. Los umbrales viven en
  configuración (por proyecto/sector), no hardcodeados.
- **Interpreters** (capa LLM) solo consumen `Finding`s + `Evidence` y producen borradores
  de `Diagnosis`, siempre con un `LLMCall` asociado.

---

## 4. Estructura objetivo

```text
agentic-seo-toolkit/
├── README.md
├── pyproject.toml
├── .gitignore
├── .env.example
├── .importlinter                 # contratos de capas (o sección en pyproject)
├── config/
│   └── project.example.yaml      # ejemplo de config de proyecto, sin credenciales
├── scripts/
│   └── export_schemas.py         # genera docs/schemas/*.json (§5)
├── src/agentic_seo/
│   ├── __init__.py
│   ├── settings.py               # carga de config (pydantic-settings + YAML)
│   ├── logging.py                # setup de logging estructurado
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py               # BaseModel común: schema_version, ids, timestamps
│   │   ├── enums.py              # taxonomías cerradas
│   │   ├── project.py            # Project / Site
│   │   ├── run.py                # Run (ejecución/colección)
│   │   ├── source.py             # Source
│   │   ├── provenance.py         # Provenance, TransformationStep, Evidence
│   │   ├── metric.py             # Metric, Period
│   │   ├── page.py
│   │   ├── search.py             # SearchPerformance
│   │   ├── analytics.py          # AnalyticsData
│   │   ├── entity.py
│   │   ├── ai_visibility.py
│   │   ├── finding.py
│   │   ├── diagnosis.py
│   │   ├── recommendation.py
│   │   ├── llm.py                # LLMCall (solo modelo)
│   │   ├── tools.py              # ToolSpec, ToolResult (solo modelo)
│   │   ├── experiment.py         # Experiment (solo modelo)
│   │   ├── state.py              # WorkflowState
│   │   └── report.py             # AuditReport
│   ├── protocols.py              # Collector, Normalizer, Analyzer, Rule, Interpreter, Reporter
│   ├── catalog/
│   │   └── finding_codes.yaml    # catálogo controlado de códigos de finding
│   ├── sources/        README.md
│   ├── collectors/     README.md
│   ├── normalizers/    README.md + gsc_csv.py (vertical slice)
│   ├── analyzers/      README.md + search_ctr.py (vertical slice)
│   ├── rules/          README.md + ctr_opportunity.py (vertical slice)
│   ├── interpreters/   README.md (vacío: capa LLM futura)
│   ├── agents/         README.md (vacío)
│   ├── workflows/      README.md (vacío)
│   ├── storage/        README.md + filesystem.py (mínimo para el slice)
│   └── reports/        README.md + assembler.py + json_report.py (vertical slice)
├── tests/
│   ├── fixtures/
│   │   └── gsc_sample.csv        # datos sintéticos, NO de clientes
│   ├── test_models.py
│   ├── test_config.py
│   ├── test_architecture.py
│   ├── test_provenance.py
│   └── test_vertical_slice.py
└── docs/
    ├── ARCHITECTURE.md
    ├── DATA_MODEL.md
    ├── DECISIONS.md
    ├── ROADMAP.md
    ├── REUSE_INVENTORY.md
    └── DATA_GOVERNANCE.md
```

Las implementaciones del vertical slice (§22) son las **únicas** implementaciones
permitidas en Fase 0, y deben ser mínimas.

---

## 5. Convenciones comunes de modelos

- **Pydantic v2** para todos los modelos.
- Jerarquía de bases (ADR-016, v3.1):
  - `AgenticBaseModel`: `model_config = ConfigDict(extra="forbid", frozen=True)` y
    `schema_version: str` (semver del esquema). Los modelos de estado (`WorkflowState`)
    pueden relajar `frozen`.
  - `ValueObject(AgenticBaseModel)`: **sin `id`**. Base de todos los value objects.
  - `EntityModel(AgenticBaseModel)`: añade `id: str` estable (prefijo + UUID:
    `fnd_…`, `dgn_…`, `rec_…`) y `revision: int >= 1` (§5.1).
- Todas las fechas en **UTC con zona horaria** (`datetime` aware). Rechazar naive datetimes.
- URLs validadas (`AnyHttpUrl` o validador propio que acepte URLs relativas donde proceda).
- `metadata: dict[str, Any]` solo como escape hatch; lo que sea estructural va en campos tipados.
- **Política única de referencias** (ADR-012):
  - **Entidades** (heredan de `EntityModel`; tienen `id` propio, ciclo de vida y se
    persisten por separado):
    `Project`, `Run`, `Source`, `Evidence`, `Metric`, `Page`, `SearchPerformance`,
    `AnalyticsData`, `Entity`, `AIVisibilityObservation`, `Finding`, `Diagnosis`,
    `Recommendation`, `LLMCall`, `Experiment`, `AuditReport`. Se referencian **siempre
    por ID** (`*_id` / `*_ids`), nunca anidadas dentro de otra entidad.
  - **Value objects** (heredan de `ValueObject`; sin identidad propia, solo tienen
    sentido dentro de su contenedor o como mensaje de contrato):
    `Period`, `Provenance`, `TransformationStep`, `ValidationPlan`, `Outcome`, `Citation`,
    `EntityMention`, `EntityRelationship`, `EvidenceLink`, `ArmSpec`, `ExperimentResult`,
    `StepRecord`, `PendingAction`, `ErrorRecord`, `ToolSpec`, `ToolResult`, `RuleParams`.
    Se **embeben** o se pasan como mensajes; no se persisten solos.
  - **Modelos de estado:** `WorkflowState` (mutable, se persiste como `state.json`).
  - **Contenedores transitorios de protocolo:** `RuleResult` (§16). No se persisten.
  - Las vistas resueltas (objetos con relaciones cargadas) solo existen en la capa
    `reports` como modelos de lectura (`AuditReportView`), nunca como modelo de almacenamiento.

### 5.1 Revisiones de entidades (ADR-019, v3.1)

Las entidades son inmutables y el almacenamiento es append-only. Un cambio de estado
(p. ej. `Run` `running → completed`, `Recommendation` `proposed → accepted`,
`Experiment` `designed → completed`) **crea una nueva revisión** con el mismo `id` y
`revision = anterior + 1` (vía `model_copy(update=...)` + re-validación).
- El storage conserva **todas** las revisiones; `get(model, id)` devuelve la última;
  `get(model, id, revision=n)` devuelve una concreta.
- `put` rechaza una revisión que no sea exactamente `última + 1` (o `1` si es nueva).
- Las referencias entre entidades usan el `id` sin revisión (apuntan a "la entidad").
  Solo `AuditReport` **fija** revisiones con el formato `"<id>@<revision>"`, para que un
  informe se pueda reproducir exactamente aunque las entidades evolucionen después.
- Exportar **JSON Schema** de todos los modelos públicos (`scripts` o test que lo genere en
  `docs/schemas/`), para que otros proyectos puedan validar contra los contratos.

---

## 6. Taxonomías (`models/enums.py`)

Cerradas en Fase 0, ampliables por ADR:

| Enum | Valores |
|---|---|
| `SourceType` | `gsc`, `ga4`, `crux`, `screaming_frog`, `dataforseo`, `serp`, `web_search`, `llm_response`, `crawler`, `manual`, `fixture` |
| `FindingCategory` | `technical_seo`, `content`, `performance`, `entity`, `search`, `geo`, `citation`, `recommendation`, `local`, `international` |
| `Severity` | `info`, `low`, `medium`, `high`, `critical` |
| `Priority` | `p0`, `p1`, `p2`, `p3` (coherente con backlogs P0/P1/P2 ya usados) |
| `Effort` | `xs`, `s`, `m`, `l`, `xl` |
| `ProducerType` (origen) | `collector`, `normalizer`, `analyzer`, `rule`, `llm`, `human`, `agent` |
| `EvidenceNature` (naturaleza epistemológica) | `observational`, `experimental`, `derived` |
| `EvidencePolarity` | `supports`, `contradicts`, `neutral` |
| `ConfidenceMethod` | `deterministic`, `heuristic`, `expert_judgment`, `llm_self_reported`, `statistical`, `calibrated` |
| `CausalClaimLevel` | `correlation`, `plausible_cause`, `confirmed_cause` |
| `ExperimentDesign` | `ab_test`, `pre_post`, `difference_in_differences`, `controlled_offline`, `observational_study` |
| `ExperimentStatus` | `designed`, `running`, `completed`, `inconclusive`, `aborted` |
| `RecommendationStatus` | `proposed`, `accepted`, `rejected`, `in_progress`, `shipped`, `verified`, `not_effective` |
| `Language` | ISO 639-1 (`es`, `en`, `fr`, …) — validado, no enum rígido |

**Separación naturaleza / origen de la evidencia (ADR-014).** `EvidenceNature` responde
"¿qué tipo de conocimiento es?"; `ProducerType` responde "¿quién lo produjo?". Son ejes
independientes. Una salida de LLM **no es un tipo de evidencia**: es una afirmación
producida por un `llm`, que a su vez cita evidencia (observacional, experimental o
derivada) o es una hipótesis. Por eso:
- `Evidence` solo puede tener `origin` ∈ {`collector`, `normalizer`, `analyzer`, `rule`, `human`}.
  Un LLM no crea `Evidence`; crea `Diagnosis` (o borradores) que **referencian** evidencia.
- Una afirmación humana sin dato asociado no es `Evidence`: va como `rationale` o
  `alternative_hypotheses`.
- La polaridad (`supports`/`contradicts`) va en la relación, no en la evidencia: la misma
  evidencia puede apoyar un diagnóstico y contradecir otro. Alinear vocabulario con
  `EvidenceAnnotation` de `ai-search-diagnostic-lab` (que ya usa polarity/strength).

### 6.1 Semántica de `confidence` (ADR-013)

`confidence` es `float` en `[0, 1]` acompañado **siempre** de:
- `confidence_method: ConfidenceMethod` (obligatorio);
- `confidence_basis: str` (obligatorio, explicación legible).

**Regla general: `confidence` NO es una probabilidad de verdad**, salvo que
`confidence_method == calibrated` y exista un procedimiento de calibración documentado y
evaluado (Fase 4). Nunca comparar ni promediar confidences de tipos de objeto distintos.

| Objeto | Qué mide `confidence` | Qué NO mide |
|---|---|---|
| `Finding` | Fiabilidad de la **observación**: ¿el dato dice realmente esto? (completitud, muestreo, umbrales de volumen). | Que el problema importe ni su causa. |
| `Diagnosis` | **Fuerza del soporte** de la explicación respecto a la evidencia disponible (cantidad, consistencia, evidencia contraria, nivel causal). | Probabilidad de que la causa sea verdadera. |
| `Recommendation` | Confianza en que la intervención **aborda** el diagnóstico. | Probabilidad de lograr el impacto esperado. |
| `Experiment.result` | Resultado estadístico (p. ej. intervalo, p-valor) en campos propios; `confidence` solo si `method == statistical`. | — |

Validadores:
- `confidence_method == deterministic` solo permitido en `Finding` producido por `rule`.
- `confidence_method == llm_self_reported` **no es válido para el campo `confidence`**.
  La confianza que un LLM declara sobre sí mismo no es una medida fiable: se guarda solo
  en `metadata["llm_self_reported_confidence"]`. El `confidence` efectivo de un objeto
  producido por LLM se calcula con `heuristic` a partir de la evidencia citada, o lo
  asigna un humano (`expert_judgment`). (El valor del enum existe para poder etiquetar y
  auditar ese metadato, no para usarlo como confianza.)
- `confidence_method == calibrated` en Fase 0 → no permitido (no hay calibración aún).
- `Diagnosis.confidence == 1.0` solo si `causal_claim_level == confirmed_cause`.

**Catálogo de códigos de finding** (`catalog/finding_codes.yaml`): cada finding lleva un
`code` estable (p. ej. `SEARCH.CTR_BELOW_EXPECTED`), con descripción, categoría y severidad
por defecto. En Fase 0 el catálogo contiene solo el código del vertical slice más 3–5
ejemplos documentados. Es la base del futuro rule engine.

---

## 7. Modelos de contexto

### 7.1 Project / Site
```text
Project
├── id
├── name
├── domain
├── countries[]
├── languages[]
├── sector (opcional)
├── confidentiality: public | client_confidential | anonymized
└── metadata
```

### 7.2 Run
Una ejecución (colección + análisis). Es la unidad de reproducibilidad.
```text
Run
├── id
├── project_id
├── started_at / finished_at
├── period: Period (start, end)          # rango de datos analizado
├── comparison_period: Period | None     # para deltas
├── config_snapshot_hash                 # hash de la config efectiva
├── code_version                         # git SHA o versión del paquete
├── tool_versions: dict[str, str]
└── status: running | completed | failed
```
v3.1: se elimina `Run.source_ids` (dependencia circular de creación con `Source.run_id`);
las fuentes de un run se derivan de `Source.run_id`. El paso a `completed`/`failed` es una
nueva revisión (§5.1); `finished_at` es obligatorio en esos estados.

### 7.3 Source
```text
Source
├── id
├── type: SourceType
├── name
├── version                  # versión de API / export / herramienta
├── collected_at
├── run_id
├── raw_location             # ruta/URI al dato raw inmutable
├── raw_hash                 # sha256 del raw
├── metadata
└── provenance: Provenance
```

---

## 8. Provenance y lineage (`models/provenance.py`)

La trazabilidad es un **modelo**, no una convención de logs.

```text
TransformationStep
├── step_id
├── producer_type: ProducerType
├── producer_id              # p. ej. "normalizers.gsc_csv" o "rules.ctr_opportunity"
├── producer_version
├── input_ids[]              # IDs de sources / objetos de entrada
├── input_hash
├── output_ids[]
├── parameters: dict         # umbrales usados, prompt_version, etc.
└── executed_at

Provenance
├── source_ids[]
├── run_id
└── steps: list[TransformationStep]

Evidence                     # entidad: se persiste por separado y se referencia por ID
├── id
├── nature: EvidenceNature   # observational | experimental | derived
├── origin: ProducerType     # collector | normalizer | analyzer | rule | human (nunca llm/agent)
├── source_id
├── experiment_id (obligatorio si nature == experimental)
├── locator                  # dónde está: fila, URL, campo, selector, query
├── observed_value           # valor observado (tipado laxo, serializable)
├── metric_id (opcional)
├── provenance: Provenance
└── note (opcional)

EvidenceLink                 # value object: relación evidencia ↔ afirmación
├── evidence_id
└── polarity: EvidencePolarity   # supports | contradicts | neutral
```

**Composición de provenance entre capas (ADR-018, v3.1).** Cada capa construye el
`Provenance` de sus salidas como: unión de los `Provenance` de sus entradas (mismo
`run_id`, `source_ids` unidos, `steps` deduplicados por `step_id` conservando orden) +
su propio `TransformationStep`. Cadena del vertical slice:

```text
Source.provenance            = [ingest(collector, "fixture")]
SearchPerformance.provenance = [ingest, normalize]
Metric.provenance            = [ingest, normalize, analyze]
Evidence/Finding.provenance  = [ingest, normalize, analyze, rule]
```

Con esto cada resultado debe poder responder:

| Pregunta | Campo |
|---|---|
| ¿De dónde salió este dato? | `Evidence.source_id` → `Source.raw_location` |
| ¿Qué herramienta lo produjo? | `TransformationStep.producer_id/version` |
| ¿Cuándo se obtuvo? | `Source.collected_at`, `TransformationStep.executed_at` |
| ¿Qué transformación sufrió? | `Provenance.steps` |
| ¿Qué regla lo utilizó? | `Finding.rule_id/rule_version` |
| ¿Qué diagnóstico lo utilizó? | `Diagnosis.supporting_finding_ids` |
| ¿Qué recomendación depende de él? | `Recommendation.supporting_diagnosis_ids` (lineage inverso: índice que construye el `ReportAssembler` al resolver el informe) |

---

## 9. Modelos de datos de dominio

### 9.1 Metric / Period
```text
Period: start (date), end (date)       # validar start <= end

Metric                       # entidad
├── id / revision
├── name                     # "ctr", "clicks", "lcp_p75"...
├── value: float
├── unit                     # "ratio", "count", "ms", "position"...
├── period: Period
├── comparison_value (opcional)
├── delta_abs / delta_pct (opcionales, derivados)
├── dimensions: dict[str, str]   # page, query, device, country...
├── source_id
└── provenance: Provenance   # v3.1
```

### 9.2 Page
URL analizada. Snapshot en el tiempo (`observed_at`, `source_id`).
Campos previstos (opcionales en Fase 0): `url`, `canonical`, `status_code`, `title`,
`meta_description`, `headings`, `content_hash`, `word_count`, `language`, `hreflang[]`,
`indexability` (+ motivo), `internal_links_out/in`, `structured_data_types[]`,
`performance_metric_ids[]`, `entity_ids[]`.
No implementar crawler.

### 9.3 SearchPerformance
Entidad (v3.1). Fila normalizada de GSC u otra fuente de búsqueda:
`id`, `revision`, `date` o `period` (al menos uno), `query`, `page`, `country`, `device`,
`search_type`, `clicks`, `impressions`, `ctr`, `position`, `source_id`, `provenance`.
Validaciones: `clicks <= impressions`, `0 <= ctr <= 1`, `position >= 1`,
coherencia `ctr ≈ clicks/impressions` (tolerancia configurable, §33).
No implementar extractor GSC.

### 9.4 AnalyticsData
Entidad (v3.1). Genérico para GA4: `id`, `revision`, `period`, `dimensions: dict[str, str]`,
`metrics: dict[str, float]`, `property_id` (opcional, no sensible), `source_id`,
`provenance`. Sin integración GA4.
**Nunca** almacenar identificadores de usuario (ver §17).

### 9.5 Entity
```text
Entity
├── id
├── name
├── type                     # Organization, Person, Product, Place, Service…
├── aliases[]
├── urls[]
├── identifiers: dict        # wikidata, gkg, sameAs, cif…
├── attributes: dict
├── relationships: list[EntityRelationship(type, target_entity_id, evidence_ids[])]
├── source_ids[]
└── provenance
```
**Relación con `ai-search-diagnostic-lab`:** ese proyecto ya tiene un `Entity` orientado a
su dataset de investigación (`id, name, category, location, attributes`). Decisión
(ADR-008): el `Entity` de este toolkit es el modelo general; el del lab sigue siendo
propio del lab y se conectará en el futuro mediante adapter. No importar ni copiar su código.

### 9.6 AIVisibility
```text
AIVisibilityObservation
├── id
├── query / prompt_id / prompt_text
├── prompt_version
├── engine                   # chatgpt, perplexity, gemini, ai_overviews…
├── engine_version / model
├── country / language
├── observed_at
├── repetition_index / repetitions_total   # respuestas no deterministas
├── response_text (o ruta a raw)
├── entities_mentioned: list[EntityMention(entity_id, position, context)]
├── citations: list[Citation(url, domain, position, entity_id?)]
├── recommendations[]         # entidades recomendadas explícitamente
├── sentiment (opcional, con basis)
├── visibility: mentioned | cited | recommended | absent
├── source_id
└── metadata
```
Alinear con el protocolo GEO Gauntlet de `geo-visibility-toolkit` (prompts, repeticiones,
scoreboards) — solo a nivel de modelo; no implementar medición.

---

## 10. Finding

Observación técnica. **No es un diagnóstico.**
```text
Finding
├── id
├── code                     # del catálogo (§6)
├── title
├── category: FindingCategory
├── severity: Severity
├── rule_id / rule_version   # obligatorio si producer_type == rule
├── producer_type
├── evidence_ids[] (min 1)
├── affected_entity_ids[] / affected_urls[]
├── metric_ids[]
├── confidence + confidence_method + confidence_basis   # §6.1: fiabilidad de la observación
├── provenance: Provenance
├── run_id
├── created_at
└── metadata
```

---

## 11. Diagnosis

Interpretación explicativa de uno o varios findings. Distingue explícitamente
observación, interpretación e hipótesis causal.
```text
Diagnosis
├── id
├── statement                        # interpretación
├── supporting_finding_ids[] (min 1)
├── evidence: list[EvidenceLink]        # con polaridad: supports / contradicts / neutral
├── causal_hypothesis (opcional)
├── causal_claim_level: CausalClaimLevel
├── alternative_hypotheses[]
├── experiment_ids[]                    # experimentos que sustentan o refutan la hipótesis
├── impact (texto + métricas afectadas)
├── confidence + confidence_method + confidence_basis   # §6.1: fuerza del soporte
├── producer_type / llm_call_id (obligatorio si producer_type == llm)
└── metadata
```
Validadores:
- `confirmed_cause` requiere al menos un `experiment_id` con estado `completed` y al
  menos una `EvidenceLink` `supports` a evidencia con `nature == experimental`.
  (En Fase 0 el validador solo comprueba la presencia de IDs; la resolución la hace el
  `ReportAssembler`.)
- Si hay alguna `EvidenceLink` con `contradicts`, `alternative_hypotheses` no puede estar vacío.

---

## 12. Recommendation

Derivada de uno o más diagnósticos, redactada como **ticket implementable**.
```text
Recommendation
├── id
├── title
├── description
├── rationale
├── supporting_diagnosis_ids[] (min 1)
├── affected_area / affected_urls[]
├── priority: Priority
├── expected_impact (texto + métrica objetivo)
├── implementation_difficulty: Effort
├── owner_team               # dev, content, seo, product…
├── acceptance_criteria[] (min 1)
├── validation: ValidationPlan(metric, baseline, target, measure_after_days, design: ExperimentDesign, experiment_id?)
├── status: RecommendationStatus
├── outcome (opcional): observed_value, measured_at, run_id, experiment_id
├── confidence + confidence_method + confidence_basis   # §6.1: ¿la intervención aborda el diagnóstico?
└── metadata
```
No crear algoritmos de priorización en Fase 0.

---

## 13. LLMCall y ToolSpec (solo modelos)

```text
LLMCall
├── id, provider, model, model_version
├── prompt_id / prompt_version / prompt_hash
├── parameters (temperature, max_tokens…)
├── input_ref / output_ref   # rutas a raw, no inline si es grande
├── tokens_in / tokens_out / cost (opcionales)
├── started_at / latency_ms
└── run_id

ToolSpec:   name, version, description, input_schema, output_schema, side_effects: bool
ToolResult: tool_name, tool_version, call_id, status, output_ref, error, started_at, finished_at
```
No instalar SDKs de LLM. Estos modelos solo fijan el contrato.

### 13.1 Experiment (solo modelo, ADR-015)

`Run` ≠ `Experiment`. Un `Run` es **una ejecución** (recoger y analizar datos). Un
`Experiment` es **un diseño para poner a prueba una hipótesis**, y normalmente abarca
varios `Run`s (línea base y posterior, o control y tratamiento).

```text
Experiment
├── id
├── project_id
├── hypothesis                      # enunciado falsable
├── diagnosis_id / recommendation_id (opcionales)   # qué pone a prueba
├── design: ExperimentDesign
├── independent_variables[]         # qué se manipula
├── dependent_metrics[]             # nombres de Metric que se miden
├── controlled_variables[]          # qué se mantiene constante
├── control: ArmSpec(description, unit_selector, run_ids[])
├── treatments: list[ArmSpec]
├── unit_of_analysis                # page, query, entity, prompt…
├── evaluation_protocol             # criterio de decisión definido ANTES de ver los datos
├── minimum_detectable_effect (opcional)
├── known_biases / threats_to_validity[]   # estacionalidad, updates de Google, no determinismo del LLM…
├── preregistered_at                # fecha de congelación del diseño
├── status: ExperimentStatus
├── result (opcional): ExperimentResult(effect_size, interval, p_value?, method, conclusion, evidence_ids[])
└── metadata
```

Validadores (v3.1, ADR-020 — separados por dónde se pueden comprobar):
- **En el modelo** (información local):
  - `result` solo si `status ∈ {completed, inconclusive}`;
  - `Evidence` con `nature == experimental` exige `experiment_id` presente (§8).
- **En el `ReportAssembler`** (requieren resolver IDs contra storage):
  - `preregistered_at` anterior al `started_at` de todo `Run` referenciado en `treatments[].run_ids`;
  - todo `Evidence.experiment_id` resuelve a un `Experiment` existente;
  - los validadores de `Diagnosis.confirmed_cause` que requieren resolución (§11).

Ámbito: este `Experiment` modela intervenciones SEO/GEO sobre el sitio (A/B de títulos,
cambios de schema con pre/post, variantes de contenido evaluadas con GEO Gauntlet). Los
experimentos de investigación sobre recuperación (BM25, dense, hybrid) siguen siendo
propiedad de `ai-search-diagnostic-lab`. Ambos deben poder mapearse al mismo vocabulario
(hipótesis, variables, protocolo), pero **no** se comparte código en Fase 0.

No implementar motor experimental, asignación de variantes ni estadística.

---

## 14. WorkflowState

Independiente del framework de orquestación, **serializable a JSON** y versionado.
```text
WorkflowState
├── schema_version
├── run_id / project_id
├── available_source_ids[]
├── completed_steps: list[StepRecord(step_name, status, started_at, finished_at)]
├── finding_ids[] / diagnosis_ids[] / recommendation_ids[]
├── pending_actions: list[PendingAction(tool_name, arguments, reason)]
├── errors: list[ErrorRecord(step, message, recoverable)]
└── metadata
```
Test: `WorkflowState` hace round-trip JSON → modelo → JSON sin pérdida.

---

## 15. AuditReport

`AuditReport` es un **manifiesto de referencias**, no un contenedor de objetos (ADR-012).
Con miles de findings, cada informe no debe copiar los objetos completos.

```text
AuditReport                  # entidad persistida: solo referencias fijadas "<id>@<revision>"
├── id / revision
├── project_id               # "<id>@<rev>"
├── run_ids[]                # uno o varios runs (p. ej. actual + comparación)
├── source_ids[]
├── evidence_ids[]           # v3.1
├── finding_ids[]
├── diagnosis_ids[]
├── recommendation_ids[]
├── metric_ids[]
├── experiment_ids[]
├── limitations[] (min 1)    # obligatorio: qué NO cubre el informe
├── audience: technical | executive
├── language
├── provenance: Provenance   # value object embebido (cómo se ensambló el informe)
├── content_hash             # sha256 de TODOS los objetos referenciados, en su revisión fijada
└── generated_at
```

`reports/assembler.py`:
- `build_audit_report(...)`: fija la última revisión de cada ID indicado, calcula
  `content_hash` y devuelve el `AuditReport`.
- `ReportAssembler.assemble(report)`: recibe un `AuditReport` + un `Repository`, resuelve
  todas las referencias fijadas y devuelve un `AuditReportView` (modelo de solo lectura
  con objetos cargados + índice de lineage inverso finding → diagnosis → recommendation)
  que consumen los `Reporter`s.
- **Valida la integridad referencial** (todo fallo es un **error**, no un aviso):
  - toda referencia fijada existe en su revisión;
  - todo `supporting_finding_id` de un diagnóstico incluido está en `finding_ids`;
  - todo `supporting_diagnosis_id` está en `diagnosis_ids`;
  - todo `evidence_id` citado por findings, diagnósticos (`EvidenceLink`) está en `evidence_ids`;
  - todo `metric_id` citado por findings/evidencia está en `metric_ids`;
  - todo `source_id` citado por evidencia/métricas está en `source_ids`;
  - todo `experiment_id` citado por diagnósticos está en `experiment_ids`;
  - los `run_id` de los objetos (campo `run_id` o `provenance.run_id`) pertenecen a `run_ids`;
  - validadores diferidos de `Experiment` y `Diagnosis` (ADR-020);
  - el `content_hash` recalculado coincide (detecta objetos alterados en storage).

Como las entidades son inmutables, el storage es append-only y el informe fija revisiones,
un informe referenciado por IDs es igual de reproducible que uno con copias.

Formatos futuros: JSON (Fase 0, vertical slice), Markdown, HTML, PDF, ES/EN. Exportar un
"bundle" autocontenido (informe + objetos) es responsabilidad de un `Reporter`, no del modelo.

---

## 16. Protocolos de capa (`protocols.py`)

`typing.Protocol` con firmas explícitas. Borrador:

```python
class Collector(Protocol):
    source_type: SourceType
    def collect(self, project: Project, run: Run) -> Source: ...   # escribe raw inmutable

class Normalizer(Protocol, Generic[T]):
    def normalize(self, source: Source) -> list[T]: ...

class Analyzer(Protocol):
    id: str; version: str
    def analyze(self, data: Sequence[AgenticBaseModel], run: Run) -> list[Metric]: ...

class RuleResult(BaseModel):         # v3.1: contenedor transitorio, no se persiste
    findings: list[Finding]
    evidence: list[Evidence]         # toda evidence_id de findings debe estar aquí

class Rule(Protocol):
    id: str; version: str; finding_code: str
    params_model: type[RuleParams]   # v3.1: subclase de RuleParams con los umbrales
    def evaluate(self, metrics: Sequence[Metric], params: RuleParams, run: Run) -> RuleResult: ...

class Interpreter(Protocol):   # futuro, capa LLM
    def interpret(self, findings: Sequence[Finding], evidence: Sequence[Evidence]) -> list[Diagnosis]: ...

class Repository(Protocol):          # storage (v3.1: revisiones)
    def put(self, obj: EntityModel) -> str: ...
    def get(self, model: type[E], id: str, revision: int | None = None) -> E: ...
    def get_many(self, model: type[E], ids: Sequence[str]) -> list[E]: ...

class Reporter(Protocol):
    format: str
    def render(self, view: AuditReportView) -> bytes: ...
```

`RuleParams` (v3.1, ADR-017): `ValueObject` base; cada regla define su subclase
(p. ej. `CtrOpportunityParams(min_impressions, max_ctr)`). Los valores se cargan de
`settings.rules[<rule_id corto>]` y se validan con `params_model`. Las reglas no importan
`settings`: reciben los parámetros ya validados.

Responsabilidades (documentar en `ARCHITECTURE.md`):
- **Sources:** definición/descriptor de fuentes externas.
- **Collectors:** obtienen datos y guardan raw. **No** transforman ni diagnostican.
- **Normalizers:** raw → modelos internos. **No** calculan juicios.
- **Analyzers:** modelos normalizados → `Metric`s/features. **No** emiten findings.
- **Rules:** métricas + umbrales → `Finding`s. Deterministas, sin LLM.
- **Interpreters:** findings → borradores de `Diagnosis` (LLM, trazado vía `LLMCall`).
- **Agents:** futuros; observan `WorkflowState`, eligen `ToolSpec`, evalúan `ToolResult`.
- **Workflows:** futuros; procesos completos (Discovery → Technical → Content → Entity → GEO → Diagnosis → Recommendations).
- **Storage:** persistencia de raw, normalizado, estado y artefactos.
- **Reports:** renderizado de `AuditReport`.

---

## 17. Configuración

- `pydantic-settings` para settings de entorno (`.env`) + YAML por proyecto.
- Soporte multi-proyecto: `config/<project>.yaml` (ignorado en git) y
  `config/project.example.yaml` (commiteado).
- Precedencia documentada: defaults en código < YAML de proyecto < variables de entorno.
- La configuración funciona **sin credenciales**: todas las fuentes son opcionales y
  `enabled: false` por defecto.

```yaml
project:
  id:
  name:
  domain:
  countries: []
  languages: []
  sector:
  confidentiality: client_confidential

sources:
  gsc:            { enabled: false, property: }
  ga4:            { enabled: false, property_id: }
  crux:           { enabled: false }
  screaming_frog: { enabled: false, export_path: }
  dataforseo:     { enabled: false }

rules:
  ctr_opportunity:
    min_impressions: 1000
    max_ctr: 0.01

ai:
  provider:
  model:

storage:
  path: ./data

reporting:
  output_path: ./output
  languages: [es, en]

logging:
  level: INFO
  format: json   # json | text
```

Revisar `parent-workspace/scripts/lib/site_config.py` y `site.local.yaml.example`: reutilizar
convenciones (nombres de claves, patrón `*.local.yaml`) si encajan; documentar en
`REUSE_INVENTORY.md`.

---

## 18. Logging

- Solo `logging` de la stdlib. Setup centralizado en `agentic_seo/logging.py`.
- Niveles DEBUG / INFO / WARNING / ERROR.
- Formato JSON opcional con campos `run_id`, `project_id`, `component`, `event`.
- **Los logs sirven para depurar; la trazabilidad vive en `Provenance`.** Nunca reconstruir
  lineage parseando logs.
- No loguear secretos, tokens ni PII (filtro básico de redacción de claves conocidas).

---

## 19. Almacenamiento (decisión de Fase 0)

Documentar en `storage/README.md` y ADR-009:

v3.1 (ADR-022):

```text
<storage.path>/<project_id>/
├── objects/
│   └── <ModelName>/<id>.jsonl     # una línea por revisión, append-only (TODAS las entidades,
│                                  #   incluidos SearchPerformance, Metric y AuditReport)
└── runs/<run_id>/
    ├── raw/<sha256><ext>          # inmutable, tal como llega
    └── state.json                 # WorkflowState

<reporting.output_path>/<project_id>/<report_id>.json   # informe renderizado (JsonReporter)
```

- El manifiesto `AuditReport` es una entidad más: vive en `objects/AuditReport/`. Se
  elimina el nombre ambiguo `report.json` y la carpeta `normalized/` de v3 (los datos
  normalizados son entidades `SearchPerformance` en `objects/`).
- Un `FilesystemRepository` por proyecto (raíz `<storage.path>/<project_id>`).
- Fase 0: filesystem + JSON/JSONL, sin dependencias adicionales.
- Riesgo conocido: un fichero por entidad no escala a millones de filas; Parquet/DuckDB en Fase 2.
- Previsto (no implementar): Parquet + DuckDB para consultas analíticas.
- `data/` y `output/` en `.gitignore`.

---

## 20. Gobierno de datos y confidencialidad (`docs/DATA_GOVERNANCE.md`)

- Datos de clientes nunca en git; fixtures siempre sintéticos o anonimizados.
- `Project.confidentiality` controla qué puede aparecer en informes públicos.
- GA4: solo agregados; prohibido almacenar IDs de usuario/cliente.
- Política de retención de raw (documentar, no implementar).
- Alinear con las reglas de confidencialidad de `geo-visibility-toolkit/AGENTS.md`.

---

## 21. Testing y calidad

Herramientas (dev): `pytest`, `ruff`, `mypy` (strict en `agentic_seo.models` y `protocols`),
`import-linter`.

Tests mínimos:

1. Todos los modelos se instancian con datos válidos.
2. La validación rechaza estructuras inválidas (campos extra, fechas naive, `clicks > impressions`, `ctr > 1`, `confirmed_cause` sin evidencia experimental, `Finding` sin evidencia…).
3. La configuración carga sin credenciales ni `.env`.
4. Todos los módulos de `agentic_seo` se importan.
5. **Contratos `import-linter`** (sustituyen a comprobaciones manuales de ciclos/capas):
   - `models` no importa ningún otro subpaquete de `agentic_seo`;
   - capas en orden: `collectors` → `normalizers` → `analyzers` → `rules` → `interpreters` → `reports` (ninguna importa a una capa posterior);
   - nadie importa `agents` ni `workflows` salvo ellos mismos;
   - `collectors`, `normalizers`, `analyzers`, `rules` no importan librerías de LLM.
6. Round-trip JSON de `WorkflowState` y `AuditReport`.
7. `ReportAssembler`: falla con un ID inexistente, con un diagnóstico que apunta a un
   finding no incluido y con un `content_hash` que no coincide.
8. Provenance: un `Finding` del vertical slice se puede trazar hasta el `raw_hash` del fixture.
8b. Política de referencias: ninguna entidad (§5) contiene como campo otra entidad
    (test por introspección de los `model_fields`).
8c. Confidence y evidencia: se rechazan `llm_self_reported` como método, `deterministic`
    fuera de un `Finding` de regla, `calibrated` en Fase 0, `Evidence` con `origin == llm`,
    `Evidence` experimental sin `experiment_id` y `confirmed_cause` sin experimento.
8d. `Experiment`: se rechaza `result` con estado `designed` (modelo) y
    `preregistered_at` posterior al inicio de un run de tratamiento (`ReportAssembler`).
8e. (v3.1) Jerarquía de bases: ningún `ValueObject` tiene `id`; toda entidad hereda de
    `EntityModel`; la clasificación de §5 coincide con el código.
8f. (v3.1) Revisiones: `put` rechaza revisiones fuera de secuencia; `get` devuelve la
    última; `get(revision=n)` devuelve la fijada; un `AuditReport` sigue resolviendo la
    revisión fijada después de que la entidad evolucione.
8g. (v3.1) Provenance compuesto: el `Finding` del slice contiene, en orden, los pasos
    `collector → normalizer → analyzer → rule`.
8h. (v3.1) `RuleResult`: toda `evidence_id` de sus findings está en su `evidence`;
    `RuleParams` inválidos (extra o tipo erróneo) se rechazan.
8i. (v3.1) `ReportAssembler`: falla si falta en el manifiesto una evidencia citada.
9. Vertical slice end-to-end (§22).
10. Exportación de JSON Schema de todos los modelos públicos sin errores.

`ruff`, `mypy`, `lint-imports` y `pytest` deben pasar sin errores.

---

## 22. Vertical slice offline (criterio de aceptación)

Único flujo implementado en Fase 0, **sin APIs, sin red, sin LLM**:

```text
tests/fixtures/gsc_sample.csv  (sintético, ~20 filas)
   ↓  storage.ingest_file: copiar a runs/<run_id>/raw/ + sha256 → Source(type=fixture), paso collector/"fixture"
   ↓  normalizers/gsc_csv.py → list[SearchPerformance] (+ paso normalizer)
   ↓  analyzers/search_ctr.py → list[Metric] (ctr, impressions por page/query) (+ paso analyzer)
   ↓  rules/ctr_opportunity.py (CtrOpportunityParams desde config) → RuleResult(findings, evidence) code=SEARCH.CTR_BELOW_EXPECTED
   ↓  storage: persistir cada entidad por ID en objects/ (append-only)
   ↓  Run: nueva revisión status=completed
   ↓  (Diagnosis/Recommendation: construidas a mano en el test, no generadas)
   ↓  build_audit_report (refs fijadas + content_hash) → ReportAssembler → AuditReportView
   ↓  reports/json_report.py → <output_path>/<project_id>/<report_id>.json
```

Objetivo: demostrar que los contratos encajan, no aportar valor analítico. No es un
extractor GSC (no hay autenticación ni llamada a API).

---

## 23. Dependencias

Runtime:
- `pydantic>=2.6,<3`
- `pydantic-settings>=2` (sustituye a `python-dotenv`: ya lee `.env`)
- `pyyaml`

Dev:
- `pytest`, `ruff`, `mypy`, `types-PyYAML`, `import-linter`

Python `>=3.11`. Gestor recomendado: `uv` (compatible con `pip install -e .[dev]`).

**No añadir:** langchain, langgraph, chromadb, weaviate, pinecone, openai, anthropic,
pandas (el slice se hace con `csv` de la stdlib; pandas/polars se evalúa en Fase 2).

---

## 24. README

Explicar:
- **Qué es:** arquitectura experimental para un sistema agentic de auditoría SEO + GEO.
- **Qué NO es todavía:** un agente, un crawler, una plataforma SaaS, un auditor
  automático, un sistema LangGraph.
- **Arquitectura:** diagrama de §3 y cómo los agentes coordinarán estas capacidades en el futuro.
- **Quickstart:** instalar, ejecutar tests, ejecutar el vertical slice.
- **Mapa del repo** y enlaces a `docs/`.

---

## 25. Decisiones (`docs/DECISIONS.md`)

Formato ADR (contexto, decisión, consecuencias, alternativas descartadas):

- **ADR-001** No reconstruir los proyectos existentes desde cero.
- **ADR-002** Separar data, analysis, rules, interpretation, diagnosis, recommendation y agent decision.
- **ADR-003** Los modelos internos son independientes del framework agentic.
- **ADR-004** No introducir LangGraph/LangChain en Fase 0.
- **ADR-005** Provenance es requisito arquitectónico y se modela explícitamente.
- **ADR-006** Los LLM no sustituyen reglas deterministas cuando estas son suficientes.
- **ADR-007** Paquete único `agentic_seo` bajo `src/`, repo git propio, carpeta sin espacios.
- **ADR-008** Propiedad de modelos compartidos (`Entity`, `AIVisibility`) frente a `ai-search-diagnostic-lab` y `geo-visibility-toolkit`: modelos propios + adapters futuros.
- **ADR-009** Almacenamiento: filesystem con raw inmutable direccionado por hash; JSON/JSONL en Fase 0.
- **ADR-010** Separación de capas verificada con `import-linter`, no solo documentada.
- **ADR-011** Recomendaciones como tickets con criterios de aceptación y ciclo de vida de re-medición.
- **ADR-012** Política de referencias: entidades por ID, value objects embebidos; `AuditReport` como manifiesto de IDs + `ReportAssembler`.
- **ADR-013** Semántica de `confidence`: no es probabilidad de verdad; significado por tipo de objeto; `confidence_method` obligatorio; la confianza que un LLM declara sobre sí mismo no cuenta.
- **ADR-014** Evidencia en dos ejes independientes: naturaleza (`EvidenceNature`) y origen (`ProducerType`); polaridad en la relación (`EvidenceLink`). Un LLM no produce evidencia.
- **ADR-015** `Experiment` como contrato distinto de `Run`; frontera con los experimentos de investigación de `ai-search-diagnostic-lab`.
- **ADR-016** (v3.1) Jerarquía de bases `AgenticBaseModel` / `ValueObject` / `EntityModel`.
- **ADR-017** (v3.1) `Rule` devuelve `RuleResult(findings, evidence)`; `RuleParams` tipados desde config.
- **ADR-018** (v3.1) `SearchPerformance`, `AnalyticsData`, `Metric` como entidades con provenance; composición de provenance por capa.
- **ADR-019** (v3.1) Revisiones de entidades; `AuditReport` fija `id@revision`; eliminación de `Run.source_ids`.
- **ADR-020** (v3.1) Validadores que requieren resolución se ejecutan en el `ReportAssembler`.
- **ADR-021** (v3.1) `AuditReport.evidence_ids`; `content_hash` sobre todo lo referenciado.
- **ADR-022** (v3.1) Layout de storage `objects/` + `runs/<run_id>/raw/`; informe renderizado en `output_path`.

---

## 26. Roadmap (`docs/ROADMAP.md`)

```text
PHASE 0  Architecture, Contracts & Vertical Slice
   ↓
PHASE 1  Data Sources & Collectors (adapters sobre scripts existentes)
   ↓
PHASE 2  Normalization & Analysis (+ Parquet/DuckDB)
   ↓
PHASE 3  SEO/GEO Rule Engine (+ catálogo de findings completo)
   ↓
PHASE 4  Evaluation Harness (gold sets, evals de reglas e interpretación LLM)
   ↓
PHASE 5  Diagnosis Engine (LLM interpreters, evaluados contra Phase 4)
   ↓
PHASE 6  Recommendation Engine (+ priorización + ciclo de re-medición)
   ↓
PHASE 7  Agentic Orchestration (solo donde supere a un workflow determinista)
   ↓
PHASE 8  Observability & Enterprise Audit System
```

Cambio respecto a v1: la **evaluación** pasa antes del diagnóstico con LLM (no se debe
introducir interpretación LLM sin evals). Para la Fase 7, definir un criterio de entrada:
un agente solo se introduce cuando haya decisiones que un workflow fijo no resuelva bien,
medido contra el harness de Fase 4.

No implementar fases futuras.

---

## 27. Reutilización de proyectos existentes (`docs/REUSE_INVENTORY.md`)

Inventariar (solo lectura) y registrar para cada capacidad: ubicación, qué hace, estado,
modelo interno destino y adapter previsto.

| Proyecto | Ubicación local | Capacidades a inventariar |
|---|---|---|
| SEO-as-Code-Toolkit | `parent-workspace/` (raíz) | `scripts/gsc/*` (fetch, oauth, análisis enterprise), `scripts/ga4/*`, `scripts/crux/*`, `scripts/sf/*` (limpieza, top issues), `scripts/lib/site_config.py`, `maestro_*.py` |
| AI-SEO-Toolkit | `ai-seo-toolkit/` | `scripts/lib`, `scripts/modules`, `scripts/orchestrator`, `prompts/` |
| programmatic-SEO | `programmatic-seo/` | `scripts/planner`, `scripts/orchestrator`, `templates/` |
| geo-ai-visibility-case-study / GEO Visibility Toolkit | `geo-visibility-toolkit/` | GEO Gauntlet (`build_gauntlet_all_prompts.py`, `check_prompt_duplicates.py`), `analyze_geo.py`, scoreboards, crawl |
| Inteligencia de mercado en búsquedas generativas | `inteligencia-mercado-busqueda-generativa/` | plantillas y metodología |
| AI Search Diagnostic Lab | `ai-search-diagnostic-lab/` | modelos `Entity`, `Document`, `Chunk`, `Query`, `InformationNeed`, `EvidenceAnnotation`; validación de datasets |

Estrategia:
```text
existing capability → adapter → internal contract
existing GSC script → GSC adapter (Collector + Normalizer) → SearchPerformance
```

---

## 28. Regla crítica: no duplicar funcionalidad

Antes de implementar cualquier funcionalidad futura:

1. buscar en los proyectos existentes (usar `REUSE_INVENTORY.md`);
2. identificar si ya existe;
3. evaluar si puede reutilizarse;
4. decidir si necesita adapter/refactor;
5. solo después crear código nuevo, y registrar la decisión.

Evitar dos implementaciones de: GSC, GA4, CrUX, Screaming Frog, crawling, semantic
mapping, entity extraction, GEO measurement, reporting, **y modelos de dominio**
(`Entity`, `Evidence`, `Query`).

---

## 29. Lo que NO hacer en Fase 0

NO: implementar agentes; escribir prompts de agentes; conectar APIs reales; implementar
GSC/GA4/CrUX/Screaming Frog/DataForSEO; crawling; RAG; vector DB; LangGraph; LangChain;
loops autónomos; generar recomendaciones automáticas; ejecutar auditorías reales; usar
datos reales de clientes; modificar proyectos existentes; hacer push a ningún remoto.

---

## 30. Criterios de aceptación

```text
[ ] parent-workspace/agentic-seo-toolkit/ existe, con repo git propio (sin remoto)
[ ] paquete src/agentic_seo importable; sin paquetes genéricos de primer nivel
[ ] estructura de carpetas creada (incluye interpreters/, catalog/)
[ ] configuración centralizada multi-proyecto, funciona sin credenciales
[ ] AgenticBaseModel con schema_version, extra=forbid, fechas UTC
[ ] taxonomías cerradas + confidence_basis + catálogo de finding codes
[ ] Project, Run, Source definidos
[ ] Provenance, TransformationStep, Evidence definidos
[ ] Metric, Period definidos
[ ] Page, SearchPerformance, AnalyticsData definidos
[ ] Entity, AIVisibilityObservation definidos
[ ] Finding, Diagnosis, Recommendation definidos (con los validadores de §10–12)
[ ] LLMCall, ToolSpec, ToolResult definidos (solo modelos)
[ ] Experiment definido (solo modelo) y enlazado desde Evidence, Diagnosis y ValidationPlan
[ ] WorkflowState definido y serializable
[ ] AuditReport solo con IDs + ReportAssembler con integridad referencial y content_hash
[ ] política entidad/value object cumplida (test 8b)
[ ] semántica de confidence y separación nature/origin aplicadas con validadores (test 8c)
[ ] (v3.1) jerarquía AgenticBaseModel/ValueObject/EntityModel (test 8e)
[ ] (v3.1) revisiones append-only y refs fijadas en AuditReport (test 8f)
[ ] (v3.1) provenance compuesto a través de las 4 capas del slice (test 8g)
[ ] (v3.1) RuleResult + RuleParams (test 8h)
[ ] (v3.1) AuditReport.evidence_ids y validadores diferidos en el assembler (tests 8d, 8i)
[ ] (v3.1) layout de storage objects/ + runs/<run_id>/raw/
[ ] protocols.py con Collector, Normalizer, Analyzer, Rule, Interpreter, Reporter
[ ] logging estructurado básico
[ ] almacenamiento decidido y mínimo implementado para el slice
[ ] vertical slice offline funcionando
[ ] JSON Schema exportado a docs/schemas/
[ ] pytest, ruff, mypy e import-linter pasan
[ ] README, ARCHITECTURE, DATA_MODEL, DECISIONS, ROADMAP, REUSE_INVENTORY, DATA_GOVERNANCE creados
[ ] no se modificaron los proyectos existentes
[ ] no se implementaron agentes ni se conectaron APIs
[ ] no se introdujo complejidad innecesaria
```

---

## 31. Resultado esperado

Al abrir `parent-workspace/agentic-seo-toolkit/` debe entenderse de inmediato:

1. qué es el sistema;
2. qué componentes tiene;
3. qué datos maneja;
4. cómo fluyen los datos (y verlo funcionar en el vertical slice);
5. dónde estarán las reglas;
6. dónde estarán los análisis;
7. dónde estará la interpretación LLM;
8. dónde estarán los agentes;
9. cómo se almacena el estado;
10. cómo se mantiene la trazabilidad (y comprobarla en un test);
11. cómo se incorporarán progresivamente las capacidades existentes.

Base arquitectónica limpia, no una demo de agente.

---

## 32. Informe obligatorio al finalizar

No implementar ninguna fase posterior. Devolver:

- **A. Archivos creados** — lista exacta.
- **B. Modelos creados** — lista y propósito.
- **C. Dependencias** — lista y justificación.
- **D. Calidad** — nº de tests y resultado; resultado de ruff, mypy e import-linter.
- **E. Decisiones arquitectónicas** — resumen de ADRs.
- **F. Reutilización** — capacidades identificadas por proyecto (de `REUSE_INVENTORY.md`).
- **G. Riesgos** — problemas arquitectónicos detectados.
- **H. Pendientes** — qué hacer en Fase 1.
- **I. Verificación** — confirmar explícitamente:

```text
No agents implemented.
No external APIs connected.
No existing project modified.
No LangGraph/LangChain implemented.
No real client data used.
```

No continuar automáticamente hacia la Fase 1.

---

## 33. Detalles de implementación fijados (v3.1)

No son cambios arquitectónicos; se fijan para que no se improvisen:

1. **Ciclo `protocols` ↔ `reports`:** `protocols.py` importa `AuditReportView` solo bajo
   `TYPE_CHECKING`; import-linter se configura con `exclude_type_checking_imports = true`.
2. **Idioma:** validación de formato ISO 639-1 (`^[a-z]{2}$`), sin dependencias nuevas.
3. **País:** texto libre (GSC usa alfa-3; no se fuerza formato).
4. **Tolerancia `ctr ≈ clicks/impressions`:** 0.01 absoluta por defecto; sobrescribible con
   `model_validate(..., context={"ctr_tolerance": x})`. Los modelos no leen la config.
5. **Ingesta del fixture:** helper de storage (`ingest_file`) que registra el paso con
   `producer_type=collector`, `producer_id="fixture"`.
6. **Códigos de finding:** se validan contra `catalog/finding_codes.yaml` en el helper del
   catálogo que usan las reglas, no dentro del modelo `Finding`.
