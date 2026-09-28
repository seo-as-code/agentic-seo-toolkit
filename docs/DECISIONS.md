# Decisiones de arquitectura (ADR)

Formato: contexto, decisión, consecuencias, alternativas descartadas. Estado de todas: **aceptada (Fase 0, spec v3.1)**.

---

### ADR-001 — No reconstruir los proyectos existentes desde cero
- **Contexto:** ya existen scripts de GSC, GA4, CrUX, Screaming Frog, GEO Gauntlet, mapas semánticos, etc.
- **Decisión:** los proyectos existentes son fuentes de capacidades. Se integran con adapters hacia contratos internos; no se copia código de forma indiscriminada.
- **Consecuencias:** hace falta un inventario (`REUSE_INVENTORY.md`) y la regla "buscar antes de implementar".
- **Descartado:** reescribir todo en el nuevo paquete (duplicación, pérdida de lo que ya está probado).

### ADR-002 — Separar data, analysis, rules, interpretation, diagnosis, recommendation y agent decision
- **Contexto:** mezclar capas lleva a meter lógica de negocio en prompts.
- **Decisión:** una capa por responsabilidad (ver `ARCHITECTURE.md` §2).
- **Consecuencias:** más módulos, pero cada uno se puede probar y sustituir por separado.
- **Descartado:** un pipeline monolítico por script.

### ADR-003 — Modelos internos independientes del framework agentic
- **Decisión:** los modelos no conocen LangGraph ni ningún otro orquestador; `WorkflowState` es JSON puro.
- **Consecuencias:** se puede cambiar de orquestador sin tocar los contratos.

### ADR-004 — No introducir LangGraph/LangChain en Fase 0
- **Decisión:** ninguna dependencia agentic; `agents/` y `workflows/` están vacíos (se comprueba en un test).
- **Descartado:** montar el orquestador antes de tener contratos validados.

### ADR-005 — Provenance como requisito arquitectónico, modelado explícitamente
- **Decisión:** `Provenance`, `TransformationStep` y `Evidence` son modelos; los logs no son la fuente de trazabilidad.

### ADR-006 — Los LLM no sustituyen reglas deterministas suficientes
- **Decisión:** las reglas viven en `rules/` sin LLM (contrato de import-linter). Los LLM solo interpretan, en `interpreters/`.

### ADR-007 — Paquete único `agentic_seo` bajo `src/`, repo git propio, carpeta sin espacios
- **Contexto:** carpetas genéricas en la raíz (`models/`, `config/`) chocaban con `parent-workspace/config`, `parent-workspace/reports` y el lab.
- **Decisión:** `agentic-seo-toolkit/src/agentic_seo/`, imports absolutos, `git init` propio y sin remoto.

### ADR-008 — Propiedad de modelos compartidos
- **Decisión:** `Entity` y `AIVisibilityObservation` son modelos propios de este toolkit. El `Entity` de `ai-search-diagnostic-lab` sigue siendo del lab; se conectarán con un adapter futuro. No se importa ni se copia su código.

### ADR-009 — Almacenamiento en filesystem con raw inmutable direccionado por hash
- **Decisión:** JSON/JSONL, sin dependencias. Raw nombrado por `sha256`. Parquet/DuckDB previstos para la Fase 2.

### ADR-010 — Separación de capas verificada con import-linter
- **Decisión:** 4 contratos en `.importlinter`, ejecutados en CI local y en `tests/test_architecture.py`.
- **Consecuencia:** import-linter no acepta subpaquetes de paquetes externos como módulo prohibido. Resuelto con un tipo de contrato propio en ADR-024 (hoy hay 6 contratos).

### ADR-011 — Recomendaciones como tickets con ciclo de vida de re-medición
- **Decisión:** `acceptance_criteria` (≥ 1), `owner_team`, `ValidationPlan`, `RecommendationStatus`, `Outcome`.

### ADR-012 — Política de referencias
- **Decisión:** las entidades se referencian por ID; los value objects se embeben. `AuditReport` es un manifiesto de IDs y `ReportAssembler` resuelve las relaciones.
- **Descartado:** informes que copian todos los objetos (no escala con miles de findings).

### ADR-013 — Semántica de `confidence`
- **Decisión:** no es probabilidad de verdad; significa algo distinto en cada tipo de objeto; `confidence_method` y `confidence_basis` son obligatorios; la confianza que un LLM declara sobre sí mismo no cuenta.

### ADR-014 — Evidencia en dos ejes: naturaleza y origen
- **Decisión:** `EvidenceNature` y `ProducerType` van por separado y la polaridad va en `EvidenceLink`. Un LLM no produce evidencia.

### ADR-015 — `Experiment` como contrato distinto de `Run`
- **Decisión:** `Experiment` modela intervenciones SEO/GEO (A/B, antes/después…). Los experimentos de recuperación (BM25, dense, hybrid) son de `ai-search-diagnostic-lab`: mismo vocabulario, sin código compartido.

### ADR-016 — Jerarquía `AgenticBaseModel` / `ValueObject` / `EntityModel` (v3.1)
- **Contexto:** la v3 ponía `id` en la base común y a la vez decía que los value objects no tienen identidad.
- **Decisión:** tres bases; solo `EntityModel` tiene `id` y `revision`.

### ADR-017 — `Rule` devuelve `RuleResult`; `RuleParams` tipados desde config (v3.1)
- **Contexto:** la regla tenía que crear `Evidence`, pero el protocolo solo devolvía `Finding`s; `RuleParams` no estaba definido.
- **Decisión:** `RuleResult(findings, evidence)` con validación de cierre (toda evidencia citada está incluida). Cada regla declara `params_model`; `rules.params_from_config` lo valida contra `settings.rules[<id corto>]`. Las reglas no importan `settings`.

### ADR-018 — `SearchPerformance`, `AnalyticsData` y `Metric` como entidades con provenance (v3.1)
- **Contexto:** sin provenance en esos modelos, la cadena se cortaba entre capas.
- **Decisión:** son entidades con `provenance`; `compose_provenance` une las entradas y añade el paso de la capa.
- **Consecuencia:** cada fila normalizada guarda todos los pasos previos. En Fase 0 hay duplicación en disco; ver riesgos.

### ADR-019 — Revisiones de entidades (v3.1)
- **Contexto:** entidades inmutables en almacenamiento append-only frente a `Run`, `Recommendation` y `Experiment` con ciclo de vida.
- **Decisión:** un cambio de estado crea una nueva revisión con el mismo `id`. `put` exige `última + 1`. `AuditReport` fija `id@revision`. Se elimina `Run.source_ids` (se deriva de `Source.run_id`).

### ADR-020 — Validadores que requieren resolución van en el `ReportAssembler` (v3.1)
- **Decisión:** el modelo valida lo local. Lo que exige consultar storage (fechas de runs, existencia y estado de experimentos, naturaleza de la evidencia enlazada) se valida al ensamblar el informe.
- **Consecuencia:** una entidad válida puede formar parte de un informe inválido. Es intencional.

### ADR-021 — `AuditReport.evidence_ids`; `content_hash` sobre todo lo referenciado (v3.1)

### ADR-022 — Layout de storage `objects/` + `runs/<run_id>/raw/` (v3.1)
- **Decisión:** todas las entidades (incluidas `SearchPerformance` y `AuditReport`) en `objects/<Model>/<id>.jsonl`; raw y `state.json` bajo `runs/<run_id>/`; informe renderizado en `<reporting.output_path>/<project_id>/<report_id>.json`.
- **Nota de implementación:** el manifiesto `AuditReport` se guarda como cualquier otra entidad en `objects/AuditReport/` (no hay un fichero `audit_report.json` aparte), para no tener dos copias del mismo objeto.

### ADR-023 — `ProducerType.REPORTER` y paso explícito de ensamblado del informe (cierre técnico de Fase 0, cierra OI-001)
- **Contexto:** `AuditReport.provenance` debía registrar cómo se ensambló el informe, pero `ProducerType` no tenía ningún valor para ello y el manifiesto se guardaba con `steps=[]`.
- **Decisión:** nuevo valor `ProducerType.REPORTER`. `build_audit_report` registra un `TransformationStep` con:
  - `producer_type=reporter`, `producer_id="reports.assembler"`, `producer_version`;
  - `input_ids` = todas las referencias fijadas (`id@revision`), incluida la del proyecto;
  - `input_hash` = `content_hash`, `output_ids` = `[report.id]`;
  - `parameters` = `{audience, language}`, `executed_at` = `generated_at`.
- **Consecuencias:**
  - `REPORTER` **no** es un origen válido de `Evidence` (la lista permitida de ADR-014 no cambia): un reporter ensambla, no observa.
  - El provenance del informe describe su ensamblado, no repite el lineage de su contenido (ese lineage está en cada objeto referenciado).
  - `Provenance.run_id` sigue siendo singular (OI-003).
- **Descartado:**
  - reutilizar `human` o `agent`, que falsearía el origen;
  - componer en el informe el provenance completo de todos los findings, que duplica datos y choca con OI-003.

### ADR-024 — Restricción de SDKs de Google/Gemini con import-linter (cierre técnico de Fase 0, cierra OI-002)
- **Contexto:** grimp reduce toda importación de un paquete externo de tipo *namespace* a su nombre raíz: `import google.genai` y `from google.oauth2 import credentials` son las dos una importación de `google`. El contrato `forbidden` nativo no puede prohibir `google.genai` sin prohibir también los clientes que necesitarán los collectors de GSC/GA4.
- **Decisión:** dos contratos más en `.importlinter`, sin dependencias nuevas:
  1. `forbidden` nativo: `normalizers`, `analyzers` y `rules` no importan **ningún** SDK de Google (`google`, `googleapiclient`, `google_auth_oauthlib`, `vertexai`). Solo los collectors hablan con las APIs de Google.
  2. Tipo de contrato propio `forbidden_external_submodules` (`tools/import_contracts.py`, registrado con `contract_types`). Toma de grimp los módulos que importan el paquete raíz y los relee con `ast` para resolver el nombre completo, incluidos `from google import genai` y las importaciones en varias líneas. Prohíbe `google.genai`, `google.generativeai`, `google.ai.generativelanguage`, `google.cloud.aiplatform` y `vertexai` en `collectors`, `normalizers`, `analyzers` y `rules`.
  - Además, `vertexai` se añade al contrato de librerías LLM.
- **Verificación:** `tests/test_architecture.py` ejecuta `lint-imports` sobre una copia temporal del paquete con un módulo de prueba. Comprueba que los clientes de GSC/GA4 (`google.oauth2`, `google.analytics.data_v1beta`, `googleapiclient`, `google_auth_oauthlib`) están permitidos en collectors, y que `google.genai` (también en varias líneas), `google.generativeai`, `vertexai` y cualquier SDK de Google fuera de collectors rompen contratos.
- **Consecuencias:** `lint-imports` hay que ejecutarlo desde la raíz del repo (para que se pueda importar `tools`). `tools/` es tooling de desarrollo y no forma parte del paquete.
- **Descartado:**
  - prohibir todo `google` en collectors (bloquea GSC/GA4);
  - un test AST independiente de import-linter (la restricción no aparecería en `lint-imports`).

---

## Asuntos abiertos

| ID | Estado | Resolución |
|---|---|---|
| OI-001 | **Cerrado** | ADR-023 |
| OI-002 | **Cerrado** | ADR-024 |
| OI-003 | **Abierto** | ver abajo |

### OI-003 — `Provenance.run_id` es singular (abierto a propósito)
`Provenance.run_id` es obligatorio y singular. Un `AuditReport` puede abarcar varios `run_ids`
(p. ej. periodo actual y periodo de comparación) y en ese caso su provenance usa el primero.
Tampoco se puede componer provenance de entradas de runs distintos (`compose_provenance` lo
rechaza). **Se mantiene sin cambios en la Fase 0.** Queda para el diseño multi-run y
multi-source de una fase futura (comparaciones entre periodos, informes que combinan GSC + GA4 +
CrUX de runs distintos, experimentos antes/después). Opciones a evaluar entonces:
`run_ids: list[str]` en `Provenance`, un tipo de provenance propio para agregados, o pasos
de "merge" explícitos.
