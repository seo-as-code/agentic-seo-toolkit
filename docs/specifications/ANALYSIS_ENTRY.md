---
STATUS: UNDER_REVIEW
TYPE: SPECIFICATION
DOMAIN: PIPELINE_INFRASTRUCTURE
IMPLEMENTATION: NOT AUTHORIZED
SPEC_ID: SPEC-PIPE-002
ROADMAP: entrada al análisis (cierra OI-003) — previa a la Fase 2 y al vertical slice del crawler nativo
RELATED: SPEC-PIPE-001 (acquisition and normalization contracts) — specified jointly; verified against 001 once 001 is VALIDATED
DECISIONS: ADR-012, ADR-014, ADR-017, ADR-018, ADR-019, ADR-020, ADR-022, ADR-025, ADR-026, ADR-028, ADR-029, ADR-036 (I-9), ADR-038, ADR-039; proposed ADR-040, ADR-041, ADR-042, ADR-043
LAST_REVIEWED: 2026-09-30
---

# SPEC-PIPE-002 — Entrada al análisis: Run, ejecutor, Analyzer, Observation y Rule

> **Estado: UNDER_REVIEW.** Las decisiones de esta especificación las ha tomado el usuario en DECIDE (2026-09-30) y
> están recogidas en dos ADRs **propuestos, no aceptados**: ADR-042 (entradas del Run y ejecutor) y ADR-043
> (Observation, DataAvailability, Analyzer y Rule). **VERIFY no se ha ejecutado.** Se verificará contra la interfaz de
> SPEC-PIPE-001 una vez esta esté VALIDATED. **No se implementa nada** hasta VERIFIED + AUTHORIZED (AGENTS.md §2–§3).
>
> Infraestructura genérica de análisis, compartida por todos los dominios. No define métricas, reglas ni findings de
> ningún dominio, y **no decide** la naturaleza de `AIVisibilityObservation` (§8).

Etiquetas (AGENTS.md §15): [F] hecho documentado · [O] observado · [I] inferencia · [H] hipótesis ·
[VR] requiere verificación · [R] recomendación.

## 1. Problema

La cadena `NormalizationOutcome → Run → Analyzer → Observation → Rule → Finding` no existe:

- [O] `Run` no registra qué consume: `Run.consumed_collection_ids` sigue pendiente (ADR-025, ADR-026, OI-003). Solo
  guarda `config_snapshot_hash`: con él no se pueden recuperar los umbrales usados.
- [O] `protocols.Analyzer.analyze(data: Sequence[AgenticBaseModel], run) -> list[Metric]` recibe objetos sueltos, sin
  saber de qué Collection, normalización o cobertura vienen.
- [O] `Rule.evaluate(metrics: Sequence[Metric], params, run)` solo recibe `Metric` y no tiene contexto: no puede aplicar
  las reglas de ausencia (COLLECTOR_ARCHITECTURE §6.3).
- [O] `Metric.value: float` no representa observaciones categóricas (estado HTTP, title ausente) ni disponibilidad.
- [O] El vertical slice de la Fase 0 lo orquesta un test (`tests/conftest.py`); no hay un ejecutor determinista del Run.
- [O] El `ReportAssembler` no comprueba el estado del Run: hoy un informe podría incluir objetos de un Run `failed`.
- [O] `measurement_kind` está documentado (COLLECTOR_ARCHITECTURE §7, 13 valores) pero no existe en código.
- [F] Tras ADR-039, un Run solo puede consumir normalizaciones **completadas** y debe fijar **qué versión** consume.

## 2. Alcance

**Incluido (genérico):**

1. `RunPlan` y entradas fijadas del Run (OI-003);
2. resolución de entradas (`AnalysisInput`) sobre el contrato de lectura de SPEC-PIPE-001 C9;
3. contrato del `Analyzer`;
4. `Observation` como única entidad de medición persistida; `Metric` como vista tipada y tipo de propiedad de catálogo;
5. `measurement_kind` (13 valores de §7, sin valores nuevos) y su regla de herencia y mezcla;
6. `DataAvailability` y sus reglas de uso, con la traducción desde `unavailable`;
7. contrato de `Rule`: `RuleInput` + `RuleContext`;
8. ejecutor determinista del Run (paquete `runs`, capa nueva);
9. cambios en `Evidence`, `Finding`, `Diagnosis`, `AuditReport` y `ReportAssembler`, con el invariante de fuente única
   de la evidencia (EV-1…EV-4);
10. separación de dominios en analyzers, rules y catálogos de propiedades;
11. migración del dominio de prueba (antiguo slice de la Fase 0, SPEC-PIPE-001 §10) al ejecutor.

**Excluido:**

- métricas, reglas, findings y catálogos de propiedades de **producción** de cualquier dominio: ninguna propiedad
  `search.*` ni semántica GSC en el núcleo (decisión 7, alternativa C);
- la naturaleza de `AIVisibilityObservation` (§8);
- diagnóstico, interpreters (LLM), composición editorial del informe, workflows y agentes;
- análisis entre fuentes, evidencia con varias fuentes, Coverage Analysis, encadenamiento de analyzers;
- cualquier fuente nueva.

## 3. Estado actual [O]

| Pieza | Hoy |
|---|---|
| `Run` | `project_id`, fechas, `period`, `comparison_period`, `config_snapshot_hash`, `code_version`, `tool_versions`, `status`; sin entradas |
| `Analyzer` | `id`, `version`, `analyze(data, run) -> list[Metric]` (solo `SearchCtrAnalyzer`) |
| `Metric` | entidad: `name`, `value: float`, `unit`, `period`, deltas, `dimensions`, `source_id`, `provenance` (ADR-018) |
| `Rule` | `evaluate(metrics, params, run) -> RuleResult(findings, evidence)` (ADR-017; solo `CtrOpportunityRule`) |
| `Evidence` | análisis (`run_id` obligatorio), `source_id` singular obligatorio, `metric_id` opcional, `provenance.source_ids` lista |
| `Finding` | `run_id`, `metric_ids` |
| `Diagnosis` | `affected_metric_ids`; `confidence_method` nunca `deterministic` |
| `AuditReport` | fija `run_ids` y `metric_ids`; `limitations` obligatorio (min 1) |
| Ids de análisis | aleatorios (`new_id`) en analyzer y regla |
| `WorkflowState` | mutable, `runs/<run_id>/state.json`, `available_collection_ids` |

## 4. Contratos

### A1 — `Run` y `RunPlan`

```text
RunPlan (value object inmutable; lo decide quien llama, nunca el ejecutor):
  period, comparison_period?
  inputs: list[PinnedInput]          # PinnedInput = (normalization_outcome_id, objects_digest)
  analyzers: list[(id, version)]
  rules: list[(id, version, params)] # params = RuleParams completos (no solo su hash)
  catalog_versions: {sources, capabilities, properties/<dominio>: version}

Run (entidad, revisiones ADR-019):
  project_id                         # identidad y aislamiento; no está en el plan
  plan: RunPlan                      # fijado en la revisión 1; no cambia
  code_version
  config_snapshot_hash               # huella de toda la configuración efectiva
  tool_versions                      # solo versiones de dependencias externas
  status, started_at, finished_at
  limitations                        # solo en la revisión de cierre (A6)
```

**Una sola fuente de verdad por dato (C7):**

- `period` y `comparison_period` viven **solo** en el plan; dejan de ser campos de nivel superior del Run.
- Las versiones de analyzers y reglas viven **solo** en el plan; `tool_versions` queda para dependencias externas.
- Los parámetros de cada regla viven **solo** en el plan y son los valores autoritativos usados;
  `config_snapshot_hash` identifica la configuración completa, no la sustituye.
- `project_id` vive solo en el Run; el ejecutor lo recibe junto al plan.
- `consumed_collection_ids` (ADR-025) es un **valor derivado** de `plan.inputs`, no un campo almacenado.

**Reglas:**

- El plan **no cambia** entre revisiones (como `IMMUTABLE_FIELDS` en `Collection`, ADR-034); solo cambian `status`,
  `finished_at` y `limitations` en el cierre.
- Solo se pueden fijar registros existentes. Como exige consultar storage, se comprueba en el resolvedor (A2) y en el
  `ReportAssembler` (A9), no en el modelo (ADR-020). Fijar uno `rejected` es válido: produce una limitación (A6).
- "Qué normalización consume un Run" (ADR-039, punto 7) queda resuelto: la que fija el plan, de forma explícita.

### A2 — Resolución de entradas

El resolvedor vive en `runs` (A8) y lee **solo** a través de los contratos de `protocols` (`NormalizationReader` y
`Repository`, SPEC-PIPE-001 C9); nunca importa `storage` ni `FilesystemRepository`. Para cada `PinnedInput`:

1. lee el `NormalizationOutcome`; si no existe → el Run falla (entrada inválida);
2. si `normalized`: recupera sus objetos con `NormalizationReader.objects_of` y comprueba `objects_digest` contra el del
   plan y el del registro; una discrepancia → el Run falla;
3. si `rejected`: no hay objetos; se registra una limitación con sus códigos;
4. construye:

```text
protocols.AnalysisInput (transitorio, no persistido; como RuleResult):
  outcome            # NormalizationOutcome: normalized | rejected, recuentos, descartes, unverified_fields, versión
  collection         # Collection: estado, cobertura, mode, import_metadata (solo lectura)
  capability         # CapabilityDescriptor: measurement_kind, subject_kind, absence_semantics por modo
  objects            # objetos normalizados de esa normalización (vacío si rejected)
```

- `AnalysisInput` vive en `protocols` (hoja importable por los analyzers). Los analyzers **no** acceden al storage.
- Los tipos de catálogo (`CapabilityDescriptor`) viven en `catalog`, que `protocols` puede importar sin ciclo [O].

### A3 — Contrato del `Analyzer`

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

- **Sustituye** al contrato actual en una sola capa (sin convivencia). `SearchCtrAnalyzer` se migra **como parte del
  dominio de prueba** (SPEC-PIPE-001 §10), no como analyzer de producción.
- El analyzer **traduce la ausencia de campo** (`unavailable`, D-1e + ADR-039) según A5. No decide si una ausencia de
  sujeto es un hallazgo: eso es de las reglas (A7).
- Las estructuras internas (p. ej. `LinkEdge`) se construyen dentro del analyzer y **no se persisten** (ADR-036 I-9);
  sus salidas persistentes son `Observation`s (y, vía reglas, `Evidence` y `Finding`).
- **Sin encadenamiento en la v1:** un analyzer consume `AnalysisInput`, nunca observaciones de otro analyzer (abierto,
  §9).

### A4 — `Observation`, `measurement_kind` y `Metric`

`Observation` es la **única entidad de medición persistida** del análisis:

| Campo | Regla |
|---|---|
| `id` | determinista: función de `run_id` + clave natural |
| clave natural | (`producer_id`, `producer_version`, `subject`, `property`, `dimensions`) — única dentro del Run |
| `subject` | `kind` (`url` \| `query` \| `domain` \| `entity` \| `location` \| `prompt` \| `serp`; ampliable por ADR) + `key` |
| `property` | id del catálogo de propiedades de un dominio |
| `value` | `JsonValue \| None`; `None` ⇔ `availability ∉ {observed, zero_value}` |
| `unit` | opcional en el modelo; obligatorio si la propiedad es de tipo métrica (validación del ejecutor) |
| `availability` | `DataAvailability` (A5) |
| `measurement_kind` | obligatorio; uno de los 13 valores de COLLECTOR_ARCHITECTURE §7 (A4.1) |
| `period` \| `observed_at` | al menos uno |
| `dimensions` | `dict[str, str]` |
| `provenance` | de análisis: `run_id` obligatorio; `source_ids`, `collection_ids` y `raw_artifact_ids` compuestos desde las entradas (no hay campos `source_id` ni `collection_ids` aparte) |

**A4.1 — `measurement_kind`.**

- Valores: **exactamente** los 13 de COLLECTOR_ARCHITECTURE §7 — `field`, `lab`, `google_interpretation`,
  `validation`, `search_reported`, `serp_observation`, `third_party_estimate`, `crawl_observation`,
  `log_observation`, `analytics`, `listing_observation`, `web_evidence`, `ai_answer`. Enum cerrado en `models`;
  ampliarlo requiere ADR.
- **Clasifica cómo se midió el dato de origen**, no si una observación es bruta o calculada.
- **La derivación no es un `measurement_kind`:** queda representada por el `TransformationStep` del analyzer en la
  provenance (`producer_type = analyzer`) y, en la evidencia, por `EvidenceNature.DERIVED` (ADR-014).
- **Herencia:** el `measurement_kind` de una observación es el de las capabilities de las entradas de las que procede
  (`AnalysisInput.capability.measurement_kind`). Ejemplo: un recuento derivado del crawl nativo es `crawl_observation`.
- **Mezcla:** si las entradas necesarias para una observación tienen `measurement_kind` distintos y no existe una
  justificación explícita, **la ejecución falla**. En esta especificación no existe todavía ningún mecanismo de
  justificación explícita (abierto, §9); por tanto, hoy toda mezcla falla.

**`Metric`** deja de ser una entidad persistida:

- el catálogo de propiedades declara si una propiedad es de tipo **métrica** (valor numérico, `unit` obligatoria,
  agregación declarada);
- `Metric` sobrevive como **vista tipada no persistida** (`value: float` validado) construida desde una `Observation`
  cuya propiedad es de tipo métrica, para las reglas numéricas;
- las referencias por **nombre** de métrica (`ValidationPlan.metric`, `Recommendation.target_metric`,
  `Experiment.dependent_metrics`) pasan a ser ids de propiedad de tipo métrica (siguen siendo `str`).

**Catálogo de propiedades:** principio aprobado — un fichero por dominio, ids con prefijo, `version` explícita,
cargador común en `catalog` con conjunto de catálogos inyectable (SPEC-PIPE-001 C1). **El formato concreto sigue
abierto** hasta el vertical slice del crawler. **No hay catálogo de propiedades de producción en esta especificación:**
el dominio de prueba usa un catálogo de prueba `fixture.*`, cargado solo por los tests, cuyo formato no compromete el
de producción.

### A5 — `DataAvailability` y reglas de uso

Enum de ADR-028: `observed`, `zero_value`, `no_data`, `insufficient_data`, `not_available`, `not_applicable`,
`not_supported`. Reglas de uso: las cinco de COLLECTOR_ARCHITECTURE §6.3, con la regla 1 **precisada**.

**Dos ausencias distintas (C3):**

- **Ausencia de un campo** dentro de un objeto autoritativo (p. ej. un documento sin `<title>`): es un **valor**, no
  una falta de datos. Se expresa como `observed` con un valor que exprese la ausencia dentro del dominio de la
  propiedad (lista vacía, `false` en una propiedad de presencia) o como `zero_value` en un recuento. **Nunca** con
  `no_data` y nunca con `value = None`. No exige condiciones de completitud de la Collection: depende solo de la
  autoridad del campo (fuera de `unavailable`).
- **Ausencia de un sujeto** en el conjunto (p. ej. una URL que no aparece): `no_data` queda **reservado** para este
  caso (ADR-028: "se preguntó con éxito y la fuente no devolvió fila para este sujeto"). Un finding de ausencia de
  sujeto exige `zero_value` explícito de la fuente, o `no_data` **y** todas estas condiciones sobre la entrada de la
  que depende:
  - las condiciones de completitud que `absence_semantics` declara **para el modo** de la Collection (SPEC-PIPE-001
    C2.1): la finalización de la Collection no basta por sí sola, y en `import_export` se exigen las entradas de
    `import_metadata` declaradas;
  - `NormalizationOutcome` `normalized` con **cero** unidades descartadas (SPEC-PIPE-001 P-16).
- `not_available`, `not_supported` e `insufficient_data` nunca generan findings de ausencia: generan limitaciones.
- **O-5:** una ausencia **nunca** se infiere de que falte una `Observation`. Solo de observaciones explícitas.

**Traducción desde los campos normalizados** (`unavailable` = no autoritativo, no necesariamente ausente;
SPEC-PIPE-001 C8):

| Campo normalizado | Resultado en el análisis |
|---|---|
| fuera de `unavailable`, con valor | `observed` (o `zero_value` si es un cero explícito de la fuente) |
| fuera de `unavailable`, vacío | ausencia de campo: `observed` con valor vacío del dominio de la propiedad, o `zero_value` en recuentos |
| `not_supported` | `not_supported` |
| `not_available` + motivo | `not_available` |
| `mapping_unverified` | **ninguna observación** derivada de ese campo; una limitación por (registro de normalización, campo); visible para las reglas en `RuleContext` (A7). No es un valor de `DataAvailability` |

**`mapping_unverified` en el análisis:** es un estado del mapeo (SPEC-PIPE-001 C8), uniforme por normalización y
registrado en `NormalizationOutcome.unverified_fields`. No produce observación; por O-5, que falte esa observación no
permite ninguna conclusión de ausencia. Una regla que dependa de esa propiedad no produce findings sobre esa Collection
y lo deja registrado en su paso de provenance.

### A6 — Limitaciones

- El Run acumula limitaciones: entradas `rejected` (con sus códigos), unidades descartadas (por motivo), campos
  `mapping_unverified` (por registro y campo), Collections `partial` o `failed`, campos no autoritativos que afectan a
  una propiedad, truncado desconocido de un import, y las que declaren los analyzers.
- Se guardan en la **revisión de cierre del Run** (`limitations: list[str]`), para que la composición del informe las
  recoja (`AuditReport.limitations`).
- "0 resultados", "no pudimos obtenerlo" y "la fuente no lo ofrece" se muestran distinto (§6.3, regla 4).
- Su **representación estructurada** sigue abierta (§9); hoy son cadenas, como `AuditReport.limitations`.

### A7 — Contrato de `Rule`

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
    collection_status, mode, capability_id
    absence_semantics (la del modo de la Collection)
    import_metadata entries exigidas por esa absence_semantics (solo import_export)
    coverage: truncated, recuentos de unidades fallidas y omitidas
    outcome: id, normalized | rejected, discarded_units, unverified_fields
  properties: entradas del catálogo de las propiedades consumidas
```

- La regla **no accede al storage** (R-1). Todo hecho de contexto que use queda en los `parameters` de su
  `TransformationStep` (R-2).
- Una regla numérica puede pedir la vista `Metric` de una observación de tipo métrica.
- `CtrOpportunityRule` se migra **como parte del dominio de prueba**, consumiendo propiedades `fixture.*`.
- **Código de finding del dominio de prueba:** `SEARCH.CTR_BELOW_EXPECTED` sale del catálogo de findings de producción
  (`catalog/finding_codes.yaml`) y pasa a un fichero de fixture del dominio de prueba en `tests/` como
  `FIXTURE.CTR_BELOW_EXPECTED`, leído por la regla de prueba con el tipo `FindingCode` existente. No cambia el cargador
  de producción (`catalog.load_catalog`/`get_code`) ni el `ReportAssembler`, que no validan códigos de finding [O]: los
  valida la regla que los emite. El cambio se hace en M3, a la vez que la regla sale de `src`, para que el catálogo de
  producción nunca declare `implemented: true` un código sin regla ni una regla de producción use un código ausente.

### A8 — Ejecutor determinista del Run

**Ubicación:** paquete nuevo `agentic_seo.runs`, capa de `pipeline-layers` situada **entre `rules` e
`interpreters`**:

```text
reports > interpreters > runs > rules > analyzers > normalizers > collectors
```

- `runs` importa `rules`, `analyzers`, `protocols`, `models` y `catalog`; lee el storage **solo** a través de los
  `Protocol`s de `protocols` (`NormalizationReader`, `Repository`), sin importar `storage` ni `FilesystemRepository`.
- **No** puede importar `interpreters`, `reports`, `workflows`, `agents` ni librerías LLM o SDK de Google: se añade a
  los contratos correspondientes (`deterministic-layers-no-llm`, `google-sdk-only-in-collectors`, `no-google-genai`,
  `nobody-imports-agents`, `models-are-leaves` y `web-is-independent` en sus listas).
- Justificación: la capa convierte el límite determinista (RULES → FINDINGS) en una comprobación automática. `Diagnosis`
  no admite confianza determinista [O], así que no puede producirse dentro del ejecutor.

**Contrato:**

```text
execute(project_id, plan: RunPlan, reader, repo, catalogs, analyzers, rules, clock) -> RunResult

RunResult (transitorio): run_ref, status, observation_ids, evidence_ids, finding_ids, limitations
```

**Secuencia:**

1. verificar, antes de crear el Run:
   - que cada analyzer y regla inyectados coinciden en id y versión con el plan;
   - que las versiones de los catálogos cargados coinciden con `plan.catalog_versions` (C8);
   si algo no coincide, no se crea el Run;
2. crear el Run (revisión 1, `running`) con el plan fijado;
3. resolver las entradas (A2);
4. ejecutar los analyzers en orden de id; validar su salida contra el catálogo de propiedades (propiedad existente y
   declarada en `produces`; tipo métrica ⇒ valor numérico y `unit`; `measurement_kind` heredado sin mezcla, A4.1);
   persistir con `put_idempotent`;
5. ejecutar las reglas en orden de id con su `RuleInput`; comprobar EV-1…EV-3 (A9); persistir evidencia y findings con
   `put_idempotent`;
6. cerrar el Run (`completed`, con limitaciones) — **siempre la última escritura**.

- **Fallo:** cualquier excepción deja el Run en `failed` (revisión de cierre). Los objetos ya escritos se quedan
  (append-only), pero ningún informe los acepta (A9). Un Run `failed` **no se reanuda**: se crea otro Run.
- **Claves deterministas (C9).** Los ids son deterministas a partir de `run_id` y su clave natural:

  | Objeto | Clave natural |
  |---|---|
  | `Observation` | (`producer_id`, `producer_version`, `subject`, `property`, `dimensions`) |
  | `Finding` | (`rule_id`, `rule_version`, `finding_code`, sujetos afectados ordenados) |
  | `Evidence` | (`rule_id`, `rule_version`, `observation_id`, `locator`) |

  Dos reglas distintas nunca colisionan (la regla forma parte de la clave); una misma evidencia citada por dos findings
  de la misma regla es el mismo objeto.
- **Determinismo:** el reloj se inyecta; `executed_at`, `started_at` y `finished_at` son metadatos de ejecución. Mismo
  plan + mismo `code_version` → observaciones y findings semánticamente iguales; solo cambian `run_id`, los ids
  derivados de él y los metadatos de ejecución.
- **Fuera del ejecutor:** elegir el plan (workflow, script o, en la Fase 7, agente); `Diagnosis` (interpreters o
  humano); composición editorial del `AuditReport` y su render; `WorkflowState` (el ejecutor no lo lee ni lo escribe).
- **Diferencia con workflows y agentes:** el ejecutor ejecuta un plan (el cómo, determinista); un workflow encadena
  procesos y decide planes (`workflows/README.md`: deterministas antes que agentic); un agente (Fase 7) elige acciones
  sobre `WorkflowState`. Ninguno de los dos entra en `runs`.

### A9 — `Evidence`, `Finding`, `Diagnosis`, `AuditReport` y `ReportAssembler`

| Objeto | Cambio |
|---|---|
| `Evidence` | `metric_id` → `observation_id`; `source_id` **se mantiene singular** (EV-1…EV-4) |
| `Finding` | `metric_ids` → `observation_ids` |
| `Diagnosis` | `affected_metric_ids` → `affected_observation_ids` |
| `AuditReport` | `metric_ids` → `observation_ids`; se fijan **solo las observaciones citadas** por la evidencia |
| `ReportAssembler` | `MANIFEST_FIELDS` y comprobaciones: `Observation` en lugar de `Metric`; **nuevo**: todo objeto de análisis pertenece a un Run `completed`; **nuevo**: los `NormalizationOutcome` fijados por cada Run del informe existen; **nuevo**: EV-1…EV-2 (ADR-020) |

`RuleResult` y su validación de cierre (ADR-017) no cambian.

**Invariante de fuente única de la evidencia (provisional).** Alcance: evidencia producida por el pipeline de análisis
que cita una observación. La evidencia experimental o humana sin observación no cambia.

- **EV-1** Una `Evidence` e con `observation_id = o` exige que `o.provenance.source_ids` tenga **exactamente un**
  elemento (cero o más de uno incumplen).
- **EV-2** `e.source_id` es igual a ese único elemento, y `e.provenance.source_ids = [e.source_id]`.
- **EV-3** Si no se cumple, **el pipeline falla explícitamente**: el ejecutor lo comprueba antes de persistir el
  `RuleResult` (el Run queda `failed`) y el `ReportAssembler` lo vuelve a comprobar al resolver `observation_id`
  (ADR-020). Nunca se elige una fuente ni se descarta la evidencia en silencio. El modelo no puede comprobarlo porque
  exige resolver la observación.
- **EV-4** Una observación **puede** tener varias fuentes; lo que no puede, mientras rija EV-1, es ser citada por
  evidencia.

**Evolución futura (abierta, no implementada):** la procedencia de varias fuentes ya se puede representar
(`Provenance.source_ids` es una lista). Toda evidencia guardada bajo EV-1 tiene exactamente una fuente, así que pasar
después a varias fuentes (lista o derivación desde la provenance) no pierde información ni hereda atribuciones
implícitas. Lo decidirá la especificación de análisis entre fuentes, relajando EV-1 de forma explícita.

### A10 — Separación de dominios

- Subpaquetes por dominio en `analyzers` y `rules` (p. ej. `crawl`, `search`, `ai_visibility`) y un catálogo de
  propiedades por dominio. **Esta especificación no crea ninguno de producción.**
- **Contrato `independence` de import-linter** entre los subpaquetes de dominio: ningún dominio importa a otro. Se
  activa cuando existan al menos dos dominios de producción con código; hasta entonces es una regla de revisión.
- El dominio de prueba vive en `tests/` y no cuenta como dominio de producción.
- La infraestructura genérica (`protocols`, `runs`, `catalog`, `models` genéricos) no depende de ningún dominio.

## 5. Invariantes

- **A-1** Un Run consume solo los `NormalizationOutcome` fijados en su plan; nunca objetos sueltos del storage.
- **A-2** Objetos sin `NormalizationOutcome` no entran en ningún Run (ADR-039 I-H); lo leído coincide con
  `objects_digest`.
- **A-3** Un finding de ausencia **de sujeto** exige las condiciones de A5; nunca se deriva de `not_available`,
  `not_supported`, `insufficient_data` ni de un campo `mapping_unverified`.
- **A-4** Toda observación, evidencia y finding lleva `run_id` y las `collection_ids` consumidas en su provenance.
- **A-5** Mismo plan + mismo código → observaciones y findings semánticamente iguales.
- **A-6** La capa de análisis no escribe objetos de adquisición ni modifica Collections o normalizaciones.
- **A-7** Esta especificación no introduce métricas ni propiedades de producción de ningún dominio.
- **O-1** `Observation` es la única entidad de medición del análisis.
- **O-2** `value is None` ⇔ `availability ∉ {observed, zero_value}`.
- **O-3** La ausencia de un campo solo se traduce desde campos autoritativos (fuera de `unavailable`), dentro del
  analyzer, como valor (`observed` vacío o `zero_value`); nunca como `no_data`.
- **O-4** `no_data` solo expresa ausencia de sujeto; un finding de ausencia de sujeto exige `zero_value` de la fuente, o
  `no_data` + condiciones de `absence_semantics` para el modo + registro `normalized` con cero descartes.
- **O-5** Nunca se infiere una ausencia de que falte una `Observation`.
- **O-6** Un campo `mapping_unverified` no produce observación; produce una limitación.
- **O-7** `measurement_kind` es uno de los 13 valores de §7, heredado de las entradas; una mezcla sin justificación
  explícita hace fallar la ejecución.
- **R-1** Una regla solo lee su `RuleInput`; nunca el storage.
- **R-2** Todo hecho de contexto que use una regla queda en su paso de provenance.
- **D-1** Ningún dominio importa a otro.
- **E-1** `runs` no importa `interpreters`, `reports`, `workflows`, `agents`, `storage` ni librerías LLM.
- **E-2** El plan del Run (entradas, digests, versiones, reglas y parámetros) se fija al crearlo y no cambia; cada dato
  del plan tiene una sola fuente de verdad.
- **E-3** El cierre `completed` es la última escritura; un informe solo incluye objetos de Runs `completed`.
- **E-4** El ejecutor no decide qué se ejecuta.
- **E-5** Un Run `failed` no se reanuda.
- **E-6** Las versiones de catálogo cargadas coinciden con las del plan, o el Run no se crea.
- **EV-1…EV-4** Fuente única de la evidencia (A9).

## 6. Dependencias

- **Requiere:** SPEC-PIPE-001 VALIDATED (`NormalizationOutcome`, `NormalizationReader`, índices, catálogos con
  `absence_semantics` por modo, dominio de prueba); ADR-042 y ADR-043 aceptados.
- **Lo necesitan:** el vertical slice del crawler nativo, y después los dominios Search/SEO (GSC) y AI Visibility
  (GEO), por separado.

## 7. ADRs

| ADR | Estado | Contenido | Enmienda o implementa (al aceptarse) |
|---|---|---|---|
| **ADR-042** — Entradas del Run y ejecutor determinista | PROPUESTA | A1, A2, A6, A8, A9 (ensamblador) | implementa ADR-025/026 (cierra OI-003); precisa `consumed_collection_ids` como derivado; retira `period`/`comparison_period` del nivel superior del Run; amplía ADR-020; cambia `pipeline-layers` (ADR-010); resuelve ADR-039 punto 7 |
| **ADR-043** — Observation, DataAvailability, Analyzer y Rule | PROPUESTA | A3, A4, A5, A7, A9 (modelos y EV), A10 | implementa ADR-028 y ADR-029; enmienda ADR-018 (`Metric` entidad), ADR-017 (firma de `Rule`), nota de compatibilidad de ADR-029, texto de ADR-036 sobre las salidas de `LinkEdge` y la regla 1 de §6.3 |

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

| Id | Decisión | ADR |
|---|---|---|
| OD-A1 | `RunPlan` con entradas, digests, versiones de catálogos, analyzers y reglas con versión y parámetros; `consumed_collection_ids` derivado | 042 |
| OD-A2 | `Observation` única entidad persistida; `Metric` vista tipada + tipo de propiedad | 043 |
| OD-A3 | cerrada: `mapping_unverified` no produce observación; limitación; `unverified_fields` en `RuleContext`; O-5 | 043 |
| OD-A4 | sustitución del `Analyzer` en una capa; el dominio de prueba recorre la cadena nueva | 043 |
| OD-A5 | principio aprobado (por dominio, prefijo, versión, cargador común); formato abierto; sin catálogo de producción | 043 |
| OD-A6a | `AnalysisInput` en `protocols` | 042 |
| OD-A6b / N3 | capa `runs` entre `rules` e `interpreters`; ejecutor de planes | 042 |
| N2 | `Rule.evaluate(RuleInput, params, run)`; `RuleContext` con hechos de adquisición | 043 |
| N7 | subpaquetes por dominio + contrato `independence` | 043 |
| Decisión 7 | alternativa C: sin `search.*` en producción; dominio de prueba `fixture.*`; `SEARCH.CTR_BELOW_EXPECTED` sale del catálogo de findings de producción en M3 | 043 |
| C2 / C3 | ausencia de sujeto por modo; `no_data` solo para sujetos | 043 |
| C7 / C8 / C9 | una fuente de verdad Run/plan; verificación de catálogos; claves deterministas completas | 042 |
| C14 | `measurement_kind`: 13 valores, herencia, mezcla = fallo | 043 |
| `Evidence.source_id` | singular con EV-1…EV-4; varias fuentes abierto | 043 |

**Siguen abiertas (no bloquean):**

- formato concreto del catálogo de propiedades y tipos de sujeto para enlaces/aristas: vertical slice;
- mecanismo de justificación explícita para mezclar `measurement_kind` (y qué `measurement_kind` tendría el resultado);
- encadenamiento de analyzers;
- limitaciones estructuradas;
- revisión de `WorkflowState` (hoy `available_collection_ids` y `runs/<run_id>/state.json`, ADR-022/033);
- naturaleza de `AIVisibilityObservation`;
- evidencia con varias fuentes (relajar EV-1).

## 10. Plan de implementación por capas (cuando se autorice, después de SPEC-PIPE-001 VALIDATED)

| Capa | Contenido | Depende de |
|---|---|---|
| M0 | modelos: `DataAvailability`, `MeasurementKind` (13 valores), `Observation`, `Run` con plan y limitaciones de cierre (y su comprobación de revisión); `Evidence`/`Finding`/`Diagnosis`/`AuditReport` con referencias a observaciones; se elimina la entidad `Metric` y su schema; schemas | ADR-042 y ADR-043 aceptados; SPEC-PIPE-001 VALIDATED |
| M1 | `protocols`: `AnalysisInput`, `Analyzer`, `Rule`, `RuleInput`, `RuleContext`; vista `Metric`; cargador de catálogos de propiedades (sin catálogo de producción) | M0 |
| M2 | paquete `runs` (resolvedor + ejecutor) y cambios de `.importlinter` | M1 |
| M3 | migración del dominio de prueba (`SearchCtrAnalyzer`, `CtrOpportunityRule`, catálogo de propiedades `fixture.*`) al ejecutor; `SEARCH.CTR_BELOW_EXPECTED` sale de `catalog/finding_codes.yaml` y pasa, como `FIXTURE.CTR_BELOW_EXPECTED`, a un fichero de fixture en `tests/` (A7); comprobaciones nuevas del `ReportAssembler` (Run `completed`, registros fijados, EV-1…EV-2) | M2 |

## 11. Criterios de verificación

**Para pasar de UNDER_REVIEW a VERIFIED:** VERIFY ejecutado (no se ha ejecutado todavía) contra SPEC-PIPE-001
VALIDATED; ADR-042 y ADR-043 aceptados; sin contradicciones con ADR-010…ADR-041; plan de tests por criterio escrito.

**Criterios de aceptación de la implementación futura:**

1. el mismo `RunPlan` ejecutado dos veces produce observaciones y findings semánticamente iguales;
2. un Run no puede consumir objetos sin `NormalizationOutcome`, ni objetos cuyo digest no coincida;
3. una entrada `rejected` produce una limitación y ningún finding de ausencia;
4. un campo `not_available`, `not_supported` o `mapping_unverified` nunca produce un finding de ausencia; un campo
   `mapping_unverified` no produce observación y sí una limitación;
5. `no_data` produce ausencia de sujeto solo con las condiciones de `absence_semantics` del modo y cero descartes; una
   Collection `import_export` `complete` sin las entradas de `import_metadata` exigidas no permite ausencia;
6. la ausencia de un campo autoritativo produce `observed` vacío o `zero_value`, nunca `no_data`;
7. que falte una observación nunca produce un finding de ausencia;
8. `Observation` con `value` y `availability` incoherentes → error de validación; una propiedad de tipo métrica sin
   valor numérico o sin `unit` → el ejecutor falla; una mezcla de `measurement_kind` → el ejecutor falla;
9. una excepción en un analyzer deja el Run `failed`; el ensamblador rechaza sus objetos;
10. un analyzer, regla o catálogo cuya versión no coincide con el plan → el Run no se crea;
11. evidencia que cita una observación con cero o varias fuentes → el Run falla; el ensamblador lo detecta también;
12. dos reglas que emiten el mismo `finding_code` sobre los mismos sujetos producen findings distintos;
13. import-linter: `runs` no puede importar `interpreters`, `reports`, `workflows`, `storage` ni LLM (test de
    arquitectura con módulo de prueba, como ADR-024);
14. el dominio de prueba pasa por el ejecutor y produce los mismos findings que el slice de la Fase 0 (con el código
    `FIXTURE.CTR_BELOW_EXPECTED`); `catalog/finding_codes.yaml` ya no contiene `SEARCH.CTR_BELOW_EXPECTED` y ningún
    código de producción con `implemented: true` carece de regla de producción;
15. pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones.

## 12. Riesgos de retrabajo

| Riesgo | Mitigación |
|---|---|
| Contrato de `Observation` sesgado por un dominio | A4 mínimo; §8 prohíbe incluir nada específico de GEO; el slice lo valida con datos de crawl |
| Formato del catálogo de propiedades decidido sin uso real | sin catálogo de producción; el de prueba no compromete el formato |
| Semántica de Search en el núcleo antes de GSC | dominio de prueba `fixture.*` |
| Volumen de observaciones en el informe | el manifiesto fija solo las citadas por la evidencia |
| Reglas de ausencia sin contexto | `RuleContext` con estado, modo, `absence_semantics`, entradas de import, cobertura, descartes y `unverified_fields` |
| Evidencia con varias fuentes mal atribuida | EV-1…EV-4: fallo explícito |
| Migración rompe el slice de la Fase 0 | capa M3 con regresión explícita (mismos findings) |
| `WorkflowState` desalineado con el Run | revisión abierta; el ejecutor no depende de él |
