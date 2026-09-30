---
STATUS: SPECIFIED — decisiones cerradas; pendiente de aceptar ADR-042 y ADR-043 (PROPUESTAS)
TYPE: SPECIFICATION
DOMAIN: PIPELINE_INFRASTRUCTURE
IMPLEMENTATION: NOT AUTHORIZED
SPEC_ID: SPEC-PIPE-002
ROADMAP: entrada al análisis (cierra OI-003) — previa a la Fase 2 y al vertical slice del crawler nativo
RELATED: SPEC-PIPE-001 (acquisition and normalization contracts) — specified jointly; implemented after it
DECISIONS: ADR-012, ADR-014, ADR-017, ADR-018, ADR-019, ADR-020, ADR-022, ADR-025, ADR-026, ADR-028, ADR-029, ADR-036 (I-9), ADR-039; proposed ADR-040, ADR-041, ADR-042, ADR-043
LAST_REVIEWED: 2026-09-30
---

# SPEC-PIPE-002 — Entrada al análisis: Run, ejecutor, Analyzer, Observation y Rule

> **Estado: SPECIFIED.** Todas las decisiones bloqueantes (OD-A1, OD-A2, OD-A4, OD-A5 principio, OD-A6, N2, N3, N7)
> están decididas por el usuario (DECIDE, 2026-09-30) y recogidas en dos ADRs **propuestos**: ADR-042 (entradas del Run y
> ejecutor) y ADR-043 (Observation, DataAvailability, Analyzer y Rule). Pasa a VERIFIED cuando ambos se acepten.
> **No se implementa nada** hasta VERIFIED + AUTHORIZED (AGENTS.md §2–§3).
>
> Infraestructura genérica de análisis, compartida por todos los dominios. No define métricas, reglas ni findings de
> ningún dominio, y **no decide** la naturaleza de `AIVisibilityObservation` (§8).

Etiquetas (AGENTS.md §15): [F] [O] [I] [H] [VR] [R] · [D] decidido por el usuario, pendiente de ADR aceptado.

## 1. Problema

La cadena `NormalizationOutcome → Run → Analyzer → Observation → Rule → Finding` no existe:

- [O] `Run` no registra qué consume: `Run.consumed_collection_ids` sigue pendiente (ADR-025, ADR-026, OI-003). Solo
  guarda `config_snapshot_hash`: con él no se pueden recuperar los umbrales usados.
- [O] `protocols.Analyzer.analyze(data: Sequence[AgenticBaseModel], run) -> list[Metric]` recibe objetos sueltos, sin
  saber de qué Collection, normalización o cobertura vienen.
- [O] `Rule.evaluate(metrics: Sequence[Metric], params, run)` solo recibe `Metric` y no tiene contexto: no puede aplicar
  las reglas de ausencia (COLLECTOR_ARCHITECTURE §6.3), que exigen el estado de la Collection y la `absence_semantics`.
- [O] `Metric.value: float` no representa observaciones categóricas (estado HTTP, title ausente) ni disponibilidad.
- [O] El vertical slice de la Fase 0 lo orquesta un test (`tests/conftest.py`); no hay un ejecutor determinista del Run.
- [O] El `ReportAssembler` no comprueba el estado del Run: hoy un informe podría incluir objetos de un Run `failed`.
- [F] Tras ADR-039, un Run solo puede consumir normalizaciones **completadas** y debe fijar **qué versión** consume.

## 2. Alcance

**Incluido (genérico):**

1. `RunPlan` y entradas fijadas del Run (OI-003);
2. resolución de entradas (`AnalysisInput`) y verificación de digests;
3. contrato del `Analyzer`;
4. `Observation` como única entidad de medición persistida; `Metric` como vista tipada y tipo de propiedad de catálogo;
5. `DataAvailability` y sus reglas de uso, con la traducción desde `unavailable`;
6. contrato de `Rule`: `RuleInput` + `RuleContext`;
7. ejecutor determinista del Run (paquete `runs`, capa nueva);
8. cambios en `Evidence`, `Finding`, `Diagnosis`, `AuditReport` y `ReportAssembler`;
9. separación de dominios en analyzers, rules y catálogos de propiedades;
10. migración del vertical slice de la Fase 0 a la cadena nueva.

**Excluido:**

- métricas, reglas, findings y el contenido de los catálogos de propiedades de cualquier dominio (salvo las dos
  propiedades que exige migrar el slice de la Fase 0, §10);
- la naturaleza de `AIVisibilityObservation` (§8);
- diagnóstico, interpreters (LLM), composición editorial del informe, workflows y agentes;
- análisis entre fuentes, Coverage Analysis, encadenamiento de analyzers;
- cualquier fuente nueva.

## 3. Estado actual [O]

| Pieza | Hoy |
|---|---|
| `Run` | `project_id`, fechas, `period`, `comparison_period`, `config_snapshot_hash`, `code_version`, `tool_versions`, `status`; sin entradas |
| `Analyzer` | `id`, `version`, `analyze(data, run) -> list[Metric]` (solo `SearchCtrAnalyzer`) |
| `Metric` | entidad: `name`, `value: float`, `unit`, `period`, deltas, `dimensions`, `source_id`, `provenance` (ADR-018) |
| `Rule` | `evaluate(metrics, params, run) -> RuleResult(findings, evidence)` (ADR-017; solo `CtrOpportunityRule`) |
| `Evidence` | análisis (`run_id` obligatorio), `metric_id` opcional |
| `Finding` | `run_id`, `metric_ids` |
| `Diagnosis` | `affected_metric_ids`; `confidence_method` nunca `deterministic` |
| `AuditReport` | fija `run_ids` y `metric_ids`; `limitations` obligatorio (min 1) |
| Ids de análisis | aleatorios (`new_id`) en analyzer y regla |
| `WorkflowState` | mutable, `runs/<run_id>/state.json`, `available_collection_ids` |

## 4. Contratos

### A1 — `RunPlan` y entradas fijadas del Run (OD-A1)

```text
RunPlan (value object inmutable; lo decide quien llama, nunca el ejecutor):
  project_id
  period, comparison_period?
  inputs: list[PinnedInput]          # PinnedInput = (normalization_outcome_id, objects_digest)
  analyzers: list[(id, version)]
  rules: list[(id, version, params)] # params = RuleParams completos (no solo su hash)
  catalog_versions: {sources, capabilities, properties/<dominio>: version}
```

- El Run se crea con su `RunPlan` y `code_version`; `config_snapshot_hash` se conserva. El plan **no cambia** entre
  revisiones del Run (como `IMMUTABLE_FIELDS` en `Collection`, ADR-034); solo cambian `status`, `finished_at` y las
  limitaciones de cierre (A6).
- `consumed_collection_ids` (ADR-025) es un **valor derivado** de `inputs`, no un campo almacenado aparte.
- Solo se pueden fijar registros existentes. Como exige consultar storage, se comprueba en el resolvedor (A2) y en el
  `ReportAssembler` (A9), no en el modelo (ADR-020). Fijar uno `rejected` es válido: produce una limitación (A6).
- "Qué normalización consume un Run" (ADR-039, punto 7) queda resuelto: la que fija el plan, de forma explícita.

### A2 — Resolución de entradas

El resolvedor vive en `runs` (A8). Para cada `PinnedInput`:

1. lee el `NormalizationOutcome`; si no existe → el Run falla (entrada inválida);
2. si `normalized`: recupera sus objetos por el índice interno (SPEC-PIPE-001 C9) y comprueba `objects_digest`
   contra el del plan y el del registro; una discrepancia → el Run falla;
3. si `rejected`: no hay objetos; se registra una limitación con sus códigos;
4. construye:

```text
protocols.AnalysisInput (transitorio, no persistido; como RuleResult):
  outcome            # NormalizationOutcome: normalized | rejected, recuentos, descartes, versión
  collection         # Collection: estado, cobertura, mode, import_metadata (solo lectura)
  capability         # CapabilityDescriptor: measurement_kind, subject_kind, absence_semantics
  objects            # objetos normalizados de esa normalización (vacío si rejected)
```

- `AnalysisInput` vive en `protocols` (hoja importable por los analyzers). Los analyzers **no** acceden al storage.
- Los tipos de catálogo (`CapabilityDescriptor`) viven en `catalog`, que `protocols` puede importar sin ciclo [O].

### A3 — Contrato del `Analyzer` (OD-A4)

```text
protocols.Analyzer:
  id, version
  accepts: capabilities / modelos normalizados que sabe leer
  produces: frozenset[property_id]
  analyze(inputs: Sequence[AnalysisInput], run: Run) -> AnalyzerResult

AnalyzerResult (transitorio):
  observations: list[Observation]
  limitations: list[str]
```

- **Sustituye** al contrato actual en una sola capa (sin convivencia). `SearchCtrAnalyzer` se migra.
- El analyzer **traduce la ausencia de campo** (`unavailable`, D-1e + ADR-039) a disponibilidad (A5). No decide si una
  ausencia de sujeto es un hallazgo: eso es de las reglas (A7).
- Las estructuras internas (p. ej. `LinkEdge`) se construyen dentro del analyzer y **no se persisten** (ADR-036 I-9);
  sus salidas persistentes son `Observation`s (y, vía reglas, `Evidence` y `Finding`).
- **Sin encadenamiento en la v1:** un analyzer consume `AnalysisInput`, nunca observaciones de otro analyzer (abierto,
  §9).

### A4 — `Observation` y `Metric` (OD-A2)

`Observation` es la **única entidad de medición persistida** del análisis:

| Campo | Regla |
|---|---|
| `id` | determinista: función de `run_id` + clave natural |
| clave natural | (`producer_id`, `producer_version`, `subject`, `property`, `dimensions`) — única dentro del Run |
| `subject` | `kind` (`url` \| `query` \| `domain` \| `entity` \| `location` \| `prompt` \| `serp`; ampliable por ADR) + `key` |
| `property` | id del catálogo de propiedades de un dominio (`crawl.*`, `search.*`, `ai.*`) |
| `value` | `JsonValue \| None`; `None` ⇔ `availability ∉ {observed, zero_value}` |
| `unit` | opcional en el modelo; obligatorio si la propiedad es de tipo métrica (A4, validación del ejecutor) |
| `availability` | `DataAvailability` (A5) |
| `measurement_kind` | obligatorio (COLLECTOR_ARCHITECTURE §7) |
| `period` \| `observed_at` | al menos uno |
| `dimensions` | `dict[str, str]` |
| `provenance` | de análisis: `run_id` obligatorio; `collection_ids` y `raw_artifact_ids` compuestos desde las entradas (no hay un campo `collection_ids` aparte) |

**`Metric`** deja de ser una entidad persistida (ADR-043 enmienda ADR-018 y la nota de compatibilidad de ADR-029):

- el catálogo de propiedades declara si una propiedad es de tipo **métrica** (valor numérico, `unit` obligatoria,
  agregación declarada);
- `Metric` sobrevive como **vista tipada no persistida** (`value: float` validado) construida desde una `Observation`
  cuya propiedad es de tipo métrica, para las reglas numéricas;
- las referencias por **nombre** de métrica (`ValidationPlan.metric`, `Recommendation.target_metric`,
  `Experiment.dependent_metrics`) pasan a ser ids de propiedad de tipo métrica (sin cambio de tipo: siguen siendo
  `str`).

**Catálogo de propiedades (OD-A5):** principio aprobado — un fichero por dominio, ids con prefijo, `version` explícita
(N5), cargador común en `catalog`. **El formato concreto sigue abierto** hasta el vertical slice; la migración de la Fase
0 usa un formato mínimo **provisional** (§10), que el slice puede cambiar subiendo la versión del catálogo.

### A5 — `DataAvailability` y reglas de uso

Enum de ADR-028: `observed`, `zero_value`, `no_data`, `insufficient_data`, `not_available`, `not_applicable`,
`not_supported`. Reglas de uso: las cinco de COLLECTOR_ARCHITECTURE §6.3, con la regla 1 **precisada**:

- **Ausencia de un campo** (dentro de un objeto): la resuelve el analyzer con la tabla de traducción.
- **Ausencia de un sujeto** (en el conjunto): solo con `zero_value`, o con `no_data` **y** todas estas condiciones sobre
  la entrada de la que depende:
  - Collection `complete`;
  - `absence_semantics` que permita interpretar la falta de fila;
  - `NormalizationOutcome` `normalized` con **cero** unidades descartadas (SPEC-PIPE-001 P-16).
- `not_available`, `not_supported` e `insufficient_data` nunca generan findings de ausencia: generan limitaciones.
- **O-5:** una ausencia **nunca** se infiere de que falte una `Observation`. Solo de observaciones explícitas con
  `no_data` o `zero_value`.

**Traducción desde los campos normalizados** (ADR-036 D-1e + ADR-039):

| Campo normalizado | Disponibilidad de la observación derivada |
|---|---|
| fuera de `unavailable`, con valor | `observed` (o `zero_value` si el valor es un cero explícito de la fuente) |
| fuera de `unavailable`, vacío | ausencia observada del campo: `zero_value` para recuentos, `no_data` para valores |
| `not_supported` | `not_supported` |
| `not_available` + motivo | `not_available` |
| `mapping_unverified` | **abierto (OD-A3)**; mientras tanto rige O-5 y ningún normalizer lo emite |

### A6 — Limitaciones

- El Run acumula limitaciones: entradas `rejected` (con sus códigos), unidades descartadas (por motivo), Collections
  `partial` o `failed`, campos no autoritativos que afectan a una propiedad, truncado desconocido de un import, y las
  que declaren los analyzers.
- Se guardan en la **revisión de cierre del Run** (`limitations: list[str]`), junto con `status` y `finished_at`, para
  que la composición del informe las recoja (`AuditReport.limitations`).
- "0 resultados", "no pudimos obtenerlo" y "la fuente no lo ofrece" se muestran distinto (§6.3, regla 4).
- Su **representación estructurada** sigue abierta (§9); hoy son cadenas, como `AuditReport.limitations`.

### A7 — Contrato de `Rule` (N2)

```text
protocols.Rule:
  id, version, finding_code, params_model        # ADR-017 sin cambios
  consumes: frozenset[property_id]
  evaluate(input: RuleInput, params: RuleParams, run: Run) -> RuleResult   # RuleResult sin cambios

RuleInput (transitorio):
  observations: list[Observation]     # solo las de las propiedades que la regla declara en `consumes`
  context: RuleContext

RuleContext (transitorio, solo lectura, derivado de las entradas fijadas del Run):
  por collection_id:
    collection_status, mode, capability_id, absence_semantics
    coverage: truncated, recuentos de unidades fallidas y omitidas
    outcome: id, normalized | rejected, discarded_units
  properties: entradas del catálogo de las propiedades consumidas
```

- La regla **no accede al storage** (R-1). Todo hecho de contexto que use queda en los `parameters` de su
  `TransformationStep` (R-2): la trazabilidad llega hasta la completitud de la adquisición.
- Una regla numérica puede pedir la vista `Metric` de una observación de tipo métrica.
- `CtrOpportunityRule` se migra: consume `search.ctr` y `search.impressions`.

### A8 — Ejecutor determinista del Run (N3, OD-A6b)

**Ubicación:** paquete nuevo `agentic_seo.runs`, capa de `pipeline-layers` situada **entre `rules` e
`interpreters`**:

```text
reports > interpreters > runs > rules > analyzers > normalizers > collectors
```

- `runs` importa `rules`, `analyzers`, `protocols`, `models` y `catalog`; lee el storage solo a través de `Protocol`s
  (como el driver de normalización), sin importar `storage`.
- **No** puede importar `interpreters`, `reports`, `workflows`, `agents` ni librerías LLM o SDK de Google: se añade a
  los contratos correspondientes (`deterministic-layers-no-llm`, `google-sdk-only-in-collectors`, `no-google-genai`,
  `nobody-imports-agents`, `models-are-leaves` y `web-is-independent` en sus listas).
- Justificación: la capa convierte el límite determinista (RULES → FINDINGS) en una comprobación automática. `Diagnosis`
  no admite confianza determinista [O], así que no puede producirse dentro del ejecutor.

**Contrato:**

```text
execute(plan: RunPlan, repo, analyzers, rules, clock) -> RunResult

RunResult (transitorio): run_ref, status, observation_ids, evidence_ids, finding_ids, limitations
```

**Secuencia:**

1. verificar que cada analyzer y regla inyectados coinciden en id y versión con el plan (si no, no se crea el Run);
2. crear el Run (revisión 1, `running`) con el plan fijado;
3. resolver las entradas (A2);
4. ejecutar los analyzers en orden de id; validar su salida contra el catálogo de propiedades (propiedad existente y
   declarada en `produces`, tipo métrica ⇒ valor numérico y `unit`); persistir con `put_idempotent`;
5. ejecutar las reglas en orden de id con su `RuleInput`; persistir evidencia y findings con `put_idempotent`;
6. cerrar el Run (`completed`, con limitaciones) — **siempre la última escritura**.

- **Fallo:** cualquier excepción deja el Run en `failed` (revisión de cierre). Los objetos ya escritos se quedan
  (append-only), pero ningún informe los acepta (A9). Un Run `failed` **no se reanuda**: se crea otro Run.
- **Determinismo:** el reloj se inyecta; `executed_at`, `started_at` y `finished_at` son metadatos de ejecución. Los ids
  de `Observation`, `Evidence` y `Finding` son deterministas a partir de `run_id` y su clave natural (para `Finding`:
  código + sujetos afectados ordenados). Mismo plan + mismo `code_version` → observaciones y findings semánticamente
  iguales; solo cambian `run_id`, los ids derivados de él y los metadatos de ejecución.
- **Fuera del ejecutor:** elegir el plan (workflow, script o, en la Fase 7, agente); `Diagnosis` (interpreters o
  humano); composición editorial del `AuditReport` (audiencia, idioma, qué diagnósticos incluir) y su render;
  `WorkflowState` (el ejecutor no lo lee ni lo escribe: un workflow incorpora el `RunResult` a su estado).
- **Diferencia con workflows y agentes:** el ejecutor ejecuta un plan (el cómo, determinista); un workflow encadena
  procesos y decide planes (`workflows/README.md`: deterministas antes que agentic); un agente (Fase 7) elige acciones
  sobre `WorkflowState`. Ninguno de los dos entra en `runs`.

### A9 — `Evidence`, `Finding`, `Diagnosis`, `AuditReport` y `ReportAssembler`

| Objeto | Cambio |
|---|---|
| `Evidence` | `metric_id` → `observation_id` |
| `Finding` | `metric_ids` → `observation_ids` |
| `Diagnosis` | `affected_metric_ids` → `affected_observation_ids` |
| `AuditReport` | `metric_ids` → `observation_ids`; se fijan **solo las observaciones citadas** por la evidencia, no todas las del Run |
| `ReportAssembler` | `MANIFEST_FIELDS` y comprobaciones: `Observation` en lugar de `Metric`; **nuevo**: todo objeto de análisis pertenece a un Run `completed`; **nuevo**: los `NormalizationOutcome` fijados por cada Run del informe existen (ADR-020) |

`RuleResult` y su validación de cierre (ADR-017) no cambian.

`Evidence.source_id` (singular, obligatorio) se toma de `provenance.source_ids` de la observación citada. Una
observación con varias fuentes solo aparece en análisis entre fuentes, que está fuera de alcance; cuando llegue, habrá que
revisar `Evidence.source_id` (abierto, §9).

### A10 — Separación de dominios (N7)

- Subpaquetes por dominio en `analyzers` y `rules` (`crawl`, `search`, `ai_visibility`) y un catálogo de propiedades
  por dominio.
- **Contrato `independence` de import-linter** entre los subpaquetes de dominio: ningún dominio importa a otro. Se
  activa cuando existan al menos dos dominios con código (el vertical slice del crawl, junto al `search` migrado de la
  Fase 0); hasta entonces es una regla de revisión.
- La infraestructura genérica (`protocols`, `runs`, `catalog`, `models` genéricos) no depende de ningún dominio.

## 5. Invariantes

- **A-1** Un Run consume solo los `NormalizationOutcome` fijados en su plan; nunca objetos sueltos del storage.
- **A-2** Objetos sin `NormalizationOutcome` no entran en ningún Run (ADR-039 I-H); lo leído coincide con
  `objects_digest`.
- **A-3** Un finding de ausencia exige las condiciones de A5; nunca se deriva de `not_available`, `not_supported`,
  `insufficient_data` ni `mapping_unverified`.
- **A-4** Toda observación, evidencia y finding lleva `run_id` y las `collection_ids` consumidas en su provenance.
- **A-5** Mismo plan + mismo código → observaciones y findings semánticamente iguales.
- **A-6** La capa de análisis no escribe objetos de adquisición ni modifica Collections o normalizaciones.
- **A-7** Esta especificación no introduce métricas ni propiedades de ningún dominio (salvo las dos provisionales de la
  migración, §10).
- **O-1** `Observation` es la única entidad de medición del análisis.
- **O-2** `value is None` ⇔ `availability ∉ {observed, zero_value}`.
- **O-3** La ausencia de un campo solo se traduce desde `unavailable`, dentro del analyzer.
- **O-4** La ausencia de un sujeto exige `zero_value`, o `no_data` + Collection `complete` + `absence_semantics` que lo
  permita + registro `normalized` con cero descartes.
- **O-5** Nunca se infiere una ausencia de que falte una `Observation`.
- **R-1** Una regla solo lee su `RuleInput`; nunca el storage.
- **R-2** Todo hecho de contexto que use una regla queda en su paso de provenance.
- **D-1** Ningún dominio importa a otro.
- **E-1** `runs` no importa `interpreters`, `reports`, `workflows`, `agents` ni librerías LLM.
- **E-2** El plan del Run (entradas, digests, versiones, reglas y parámetros) se fija al crearlo y no cambia.
- **E-3** El cierre `completed` es la última escritura; un informe solo incluye objetos de Runs `completed`.
- **E-4** El ejecutor no decide qué se ejecuta.
- **E-5** Un Run `failed` no se reanuda.

## 6. Dependencias

- **Requiere:** SPEC-PIPE-001 implementada hasta L5 (`NormalizationOutcome`, índices, catálogos con
  `absence_semantics`); ADR-042 y ADR-043 aceptados.
- **Lo necesitan:** el vertical slice del crawler nativo, y después los dominios Search/SEO (GSC) y AI Visibility
  (GEO), por separado.

## 7. ADRs

| ADR | Estado | Contenido | Enmienda o implementa |
|---|---|---|---|
| **ADR-042** — Entradas del Run y ejecutor determinista | PROPUESTA | A1, A2, A6, A8, A9 (parte de ensamblador) | implementa ADR-025/026 (cierra OI-003); precisa `consumed_collection_ids` como derivado; amplía ADR-020; cambia `pipeline-layers` (ADR-010); resuelve ADR-039 punto 7 |
| **ADR-043** — Observation, DataAvailability, Analyzer y Rule | PROPUESTA | A3, A4, A5, A7, A9 (modelos), A10 | implementa ADR-028 y ADR-029; enmienda ADR-018 (`Metric` entidad), ADR-017 (firma de `Rule`), nota de compatibilidad de ADR-029, texto de ADR-036 sobre las salidas de `LinkEdge` y la regla 1 de §6.3 |

## 8. `AIVisibilityObservation`: decisión abierta (no se toma aquí)

- [O] Hoy es un modelo con forma de dato de adquisición (`raw_artifact_id`, `source_id`).
- [F] ADR-029 descartó modelos de observación separados por tipo; `Observation` es de análisis (`run_id` obligatorio).
- Las opciones (objeto normalizado del dominio GEO, especialización de `Observation`, otra abstracción) **no se
  evalúan aquí**. Se decidirán en la especificación del dominio GEO.
- **Restricción para no condicionar la decisión:** A4 no incluye nada específico de respuestas de IA, y ningún contrato
  de esta especificación depende de `AIVisibilityObservation`.
- **Nota de nombres (sin decidir nada):** con A4, "Observation" designa un objeto de análisis. Si el dominio GEO decide
  que su objeto es normalizado (de adquisición), convendrá que su nombre no lo confunda con `Observation`.

## 9. Decisiones

| Id | Decisión [D] | ADR |
|---|---|---|
| OD-A1 | `RunPlan`: outcomes + digests, versiones de catálogos, analyzers y reglas con versiones y parámetros; `consumed_collection_ids` derivado | 042 |
| OD-A2 | `Observation` única entidad persistida; `Metric` vista tipada + tipo de propiedad | 043 |
| OD-A3 | invariante O-5 aprobado; **representación abierta** | 043 (invariante) |
| OD-A4 | sustitución del `Analyzer` en una capa; el slice de la Fase 0 recorre la cadena nueva | 043 |
| OD-A5 | principio aprobado (por dominio, prefijo, versión, cargador común); **formato abierto** | 043 |
| OD-A6a | `AnalysisInput` en `protocols` | 042 |
| OD-A6b / N3 | capa `runs` entre `rules` e `interpreters`; ejecutor de planes | 042 |
| N2 | `Rule.evaluate(RuleInput, params, run)`; `RuleContext` con hechos de adquisición | 043 |
| N7 | subpaquetes por dominio + contrato `independence` | 043 |

**Siguen abiertas (no bloquean):**

- representación de `mapping_unverified` en el análisis (OD-A3);
- formato concreto del catálogo de propiedades (OD-A5) y tipos de sujeto para enlaces/aristas: vertical slice;
- encadenamiento de analyzers;
- limitaciones estructuradas;
- revisión de `WorkflowState` (hoy `available_collection_ids` y `runs/<run_id>/state.json`, ADR-022/033);
- naturaleza de `AIVisibilityObservation`;
- `Evidence.source_id` para observaciones con varias fuentes (análisis entre fuentes).

## 10. Plan de implementación por capas (cuando se autorice, después de SPEC-PIPE-001 L5)

| Capa | Contenido | Depende de |
|---|---|---|
| M0 | modelos: `DataAvailability`, `Observation`, `Run` con plan y limitaciones de cierre (y su comprobación de revisión); `Evidence`/`Finding`/`Diagnosis`/`AuditReport` con referencias a observaciones; se elimina la entidad `Metric` y su schema; schemas | ADR-042 y ADR-043 aceptados; SPEC-PIPE-001 L5 |
| M1 | `protocols`: `AnalysisInput`, `Analyzer`, `Rule`, `RuleInput`, `RuleContext`; vista `Metric`; catálogo de propiedades **provisional** con dos entradas (`search.ctr`, `search.impressions`) y su cargador | M0 |
| M2 | paquete `runs` (resolvedor + ejecutor) y cambios de `.importlinter`; subpaquetes de dominio (`search` para lo migrado) | M1 |
| M3 | migración de `SearchCtrAnalyzer`, `CtrOpportunityRule` y del vertical slice de la Fase 0 al ejecutor; comprobaciones nuevas del `ReportAssembler` | M2 |

Las dos propiedades `search.*` de M1 no adelantan el dominio Search/SEO: son la migración del slice existente.

## 11. Criterios de verificación

**Para pasar de SPECIFIED a VERIFIED:** ADR-042 y ADR-043 aceptados; la interfaz con SPEC-PIPE-001
(`NormalizationOutcome`, `objects_digest`, `discarded_units`, `absence_semantics`) confirmada; sin contradicciones con
ADR-010…ADR-041 (registro de VERIFY del 2026-09-30: contradicciones resueltas por enmiendas explícitas).

**Criterios de aceptación de la implementación futura:**

1. el mismo `RunPlan` ejecutado dos veces produce observaciones y findings semánticamente iguales;
2. un Run no puede consumir objetos sin `NormalizationOutcome`, ni objetos cuyo digest no coincida;
3. una entrada `rejected` produce una limitación y ningún finding de ausencia;
4. un campo `not_available`, `not_supported` o `mapping_unverified` nunca produce un finding de ausencia;
5. `no_data` produce ausencia solo con Collection `complete`, `absence_semantics` que lo permita y cero descartes;
6. que falte una observación nunca produce un finding de ausencia;
7. `Observation` con `value` y `availability` incoherentes → error de validación; una propiedad de tipo métrica sin
   valor numérico o sin `unit` → el ejecutor falla;
8. una excepción en un analyzer deja el Run `failed`; el ensamblador rechaza sus objetos;
9. una regla con un plan cuya versión no coincide con la inyectada → el Run no se crea;
10. import-linter: `runs` no puede importar `interpreters`, `reports`, `workflows` ni LLM (test de arquitectura con
    módulo de prueba, como ADR-024);
11. el vertical slice de la Fase 0 pasa por el ejecutor y produce los mismos findings que hoy;
12. pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones.

## 12. Riesgos de retrabajo

| Riesgo | Mitigación |
|---|---|
| Contrato de `Observation` sesgado por un dominio | A4 mínimo; §8 prohíbe incluir nada específico de GEO; el slice lo valida con datos de crawl |
| Formato del catálogo de propiedades decidido sin uso real | formato provisional y versionado; se fija tras el slice |
| Volumen de observaciones en el informe | el manifiesto fija solo las citadas por la evidencia |
| Reglas de ausencia sin contexto | `RuleContext` con estado, cobertura, `absence_semantics` y descartes |
| Migración rompe el slice de la Fase 0 | capa M3 con regresión explícita (mismos findings) |
| `WorkflowState` desalineado con el Run | revisión abierta; el ejecutor no depende de él |
