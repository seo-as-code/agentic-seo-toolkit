# Decisiones de arquitectura (ADR)

> **Nota de nomenclatura (diciembre de 2026):** «GEO Gauntlet» se publicó como [ai-visibility-benchmark](https://github.com/seo-as-code/ai-visibility-benchmark) y «AI Search Diagnostic Lab» como [glassbox-ai-search](https://github.com/seo-as-code/glassbox-ai-search). Este documento conserva los nombres originales porque es un registro histórico.

Formato: contexto, decisión, consecuencias, alternativas descartadas.
Estado:
- ADR-001 a ADR-024: **aceptadas e implementadas** (Fase 0, spec v3.1 + cierre técnico);
- ADR-025 a ADR-031: **aceptadas, pendientes de implementar** (cierre de la Fase 1A). ADR-027 concretada por ADR-040
  (2026-10-04);
- ADR-032: **diferida**;
- ADR-033: **aceptada e implementada** (migración previa a la Fase 1B.1);
- ADR-034: **aceptada e implementada** (infraestructura de adquisición, Fase 1B.1). Implementa parte de ADR-025, ADR-026 y ADR-028. **Enmendada por ADR-040** (2026-10-04: huella con `mode`, identidad inmutable con `mode` e `import_metadata`, diferidos C-D); enmienda **no implementada**;
- ADR-035: **aceptada e implementada** (Website/HTTP + native crawler, Fase 1B.2);
- ADR-036: **aceptada con enmienda e implementada** (modelo normalizado de crawl, D-1, Fase 1B.3a). **Enmienda A2** (Screaming Frog, Round 3): aceptada, **no implementada**. **Enmendada por ADR-041** (2026-10-04: D-1d sustituida, consecuencia de I-13); enmienda **no implementada**;
- ADR-037: **aceptada e implementada** (escritura idempotente en storage, Fase 1B.3a);
- ADR-038: **aceptada con enmienda A1** (estructura de `import_metadata`, OD-1 V2; opción A de cobertura); **no implementada** (contexto de importación y cobertura en fuentes `import_export`). OD-9 (acotado) cerrado en ADR-039;
- ADR-039: **aceptada; no implementada** (`NormalizationOutcome` general y nivel `mapping_unverified`; cierra OD-9 acotado y OD-12; enmienda el texto de ADR-036 D-1e). **Ampliada por ADR-041** (2026-10-04);
- ADR-040 y ADR-041: **ACEPTADAS** (DECIDE del usuario, 2026-10-04; infraestructura genérica, SPEC-PIPE-001). **No implementadas**; implementación **autorizada** (AUTHORIZE de SPEC-PIPE-001, 2026-10-04; capas L0–L5 con gates). Sus enmiendas a ADR-027, ADR-034, ADR-036 y ADR-039 están aplicadas como notas en esas ADR;
- ADR-042 y ADR-043: **PROPUESTAS** (SPEC-PIPE-002); no aceptadas ni implementadas. Sus enmiendas propuestas **no se aplican** al texto de las ADR afectadas hasta su aceptación.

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
- **Consecuencia:** import-linter no acepta subpaquetes de paquetes externos como módulo prohibido. Resuelto con un tipo de contrato propio en ADR-024 (6 en la Fase 0; 8 desde ADR-035).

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
- **Modificada por ADR-033:** el raw ya no está bajo `runs/<run_id>/raw/`, sino bajo `collections/<collection_id>/raw/`. `runs/<run_id>/` conserva `state.json`.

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

## Decisiones de la Fase 1A (cierre de arquitectura)

Aprobadas en la revisión de la Fase 1A (`PHASE1A_REVIEW.md`, registro histórico). Son
**decisiones de diseño**: el código de la Fase 0 **no se ha cambiado** todavía. Se
implementan a partir de la Fase 1B.1. Correspondencia con los identificadores de la revisión:
ADR-025 = P01, ADR-026 = P02, ADR-027 = P03, ADR-028 = P04, ADR-029 = P05, ADR-030 = P06,
ADR-031 = P07, ADR-032 = P08. Detalle de diseño en `COLLECTOR_ARCHITECTURE.md`,
`SEARCH_INTELLIGENCE.md` y `COMPETITOR_MODEL.md`.

### ADR-025 (P01) — Collection separada de Run; Source, Collection y RawArtifact como tres capas
- **Contexto:**
  - `Run` mezclaba adquisición y análisis;
  - la entidad `Source` de la Fase 0 guarda un fichero raw atado a un run, así que el raw no se puede reutilizar entre análisis.
- **Decisión** (H-1, H-2, H-3, H-7 aprobadas):
  - **Source** = proveedor o sistema de datos (GSC, Screaming Frog, DataForSEO…). **No se renombra** y **no se usa** como sustituto de RawArtifact;
  - **Collection** = una adquisición concreta: una fuente × una capability × una configuración, con request, cobertura, intentos y `import_metadata`;
  - **RawArtifact** = la respuesta, fichero u objeto físico adquirido, con hash. Pertenece conceptualmente a una Collection;
  - **Run** = ejecución de **análisis**. Consume 1..N collections (`consumed_collection_ids`) y no representa adquisición.
  - Una collection se puede reutilizar en varios runs.
- **Alternativas descartadas:**
  - Collection dentro de Run (1:N), que impide reutilizarla;
  - request y cobertura dentro de `Source`;
  - renombrar `Source` a `RawArtifact` (propuesta H-1 original, rechazada en la revisión).
- **Consecuencias:**
  - nueva entidad `Collection` + `CollectionStatus`, `AcquisitionOutcome`, `CoverageReport`;
  - nueva entidad `RawArtifact`;
  - `Run` gana `consumed_collection_ids`.
  - **Pendiente para la 1B.1** (aclaraciones C-1 y C-2, `PHASE1A_REPORT.md`): la migración de la entidad `Source` de la Fase 0 (que hoy hace de raw artifact) y la ubicación física del raw. → **Resuelto en ADR-033.**
- **Compatibilidad con Fase 0:** rompe `Source` y `Run` en la migración de la 1B.1.
- **Nota posterior:** `Collection` con estado, intentos y fingerprint implementada en **ADR-034**; `CoverageReport` y `Run.consumed_collection_ids` siguen pendientes.

### ADR-026 (P02) — Provenance basada en collections (cierra el diseño de OI-003, alternativa A)
- **Contexto:** `Provenance.run_id` singular no representa objetos que combinan adquisiciones de fuentes y momentos distintos, que es lo normal en GSC, GA4, CrUX, PSI, SF, DataForSEO, JetOctopus, Uberall y GEO.
- **Decisión:** alternativa **A**. Dos procedencias:
  - **provenance de adquisición:** Collection → RawArtifact → normalizado. Lleva `collection_ids` y `raw_artifact_ids`; `run_id` opcional;
  - **provenance de análisis:** Run → Observation, Evidence, Finding, Diagnosis y Recommendation. Lleva `run_id` (obligatorio) y `collection_ids` consumidas.
  - `Provenance` incorpora `collection_ids: list[str]`.
  - Ubicación de cada campo por tipo de objeto en `COLLECTOR_ARCHITECTURE.md` §5.1.
- **Alternativas descartadas:**
  - B, `run_ids: list` (mantiene la mezcla adquisición/análisis y no registra la cobertura);
  - C, `DerivedProvenance` (más complejo y duplica provenance en objetos de volumen);
  - D, re-ingestar raws en cada run (duplica datos y falsea "cuándo se obtuvo").
- **Consecuencias:** cambian `Provenance`, `compose_provenance` y la comprobación de runs del `ReportAssembler`.
- **Compatibilidad con Fase 0:** rompe parcialmente (`run_id` pasa a opcional en objetos de adquisición).
- **Nota posterior:** provenance de adquisición implementada en ADR-033 y ADR-034 (la `Collection` no lleva provenance, según §5.1). Falta `Run.consumed_collection_ids`.

### ADR-027 (P03) — Catálogos de sources y capabilities
- **Contexto:** Source ≠ Capability (relación N:M). Un enum por proveedor o API no escala.
- **Decisión** (H-6 aprobada):
  - catálogos versionados en YAML (`catalog/sources.yaml`, `catalog/capabilities.yaml`), como `finding_codes.yaml`;
  - los tipos en código son **pocos y estables**;
  - añadir un proveedor = añadir una entrada de catálogo, sin romper el modelo.
- **Alternativas descartadas:**
  - entidades persistidas por fuente;
  - ampliar `SourceType` con cada proveedor.
- **Consecuencias:** el papel de `SourceType` (clave corta alineada con el catálogo o retirada gradual) se concreta al implementar el catálogo. No se añaden valores al enum en la Fase 1A.
- **Nota posterior (ADR-035):** la Source `native_crawler` usa `SourceType.CRAWLER`; no se añade `WEBSITE`. Sus capabilities son constantes del collector hasta el catálogo (1B.4).
- **Nota posterior (ADR-040, aceptada el 2026-10-04; no implementada):** el papel de `SourceType` queda concretado: el enum
  se **congela** (no se amplía ni decide nada nuevo) y el catálogo es la autoridad; su retirada sigue abierta. Cada
  fichero de catálogo declara `version`; el cargador devuelve un `CatalogSet` inyectable (producción o prueba);
  `CapabilityDescriptor` declara por modo el `normalizer_id` y, cuando la haya, `absence_semantics` (estructura
  detallada abierta); una capability `import_export` referencia su catálogo de importación solo por id. Contenido de
  producción en SPEC-PIPE-001: solo `native_crawler`.
- **Compatibilidad con Fase 0:** compatible por ahora (el enum no cambia).

### ADR-028 (P04) — Semántica de ausencia y disponibilidad
- **Contexto:** "0 resultados", "no pudimos obtenerlo" y "la fuente no lo ofrece" producen diagnósticos falsos si se confunden.
- **Decisión:** tres niveles separados:
  - `CollectionStatus` (complete, partial, failed, not_attempted);
  - `AcquisitionOutcome` (ok, ok_empty, rate_limited, auth_failed, timeout, malformed_response…);
  - `DataAvailability` (`observed`, `zero_value`, `no_data`, `insufficient_data`, `not_available`, `not_applicable`, `not_supported`);
  - más las **5 reglas de uso** de `COLLECTOR_ARCHITECTURE.md` §6.3, incluida "celda vacía en un export ≠ ausencia".
- **Alternativas descartadas:**
  - `None` o 0;
  - un único enum de estado.
- **Consecuencias:** toda regla de ausencia consulta la cobertura; los informes distinguen los tres casos.
- **Compatibilidad con Fase 0:** aditiva en modelos nuevos; afecta a las métricas vía ADR-029.
- **Nota posterior (ADR-034):** implementados `CollectionStatus` (más los estados no terminales `requested` y `acquiring`) y `AcquisitionOutcome`. `CoverageReport` y `DataAvailability` quedan diferidos hasta que tengan consumidor (collectors y `Observation`).
- **Nota posterior (ADR-035):** `CoverageReport` implementado (con `skipped_units` y `SkipReason`). Para `http.*` y `crawl.*`, un estado HTTP recibido es un dato, no un `AcquisitionOutcome`. `DataAvailability` sigue diferido.

### ADR-029 (P05) — Observation como abstracción general; Metric se conserva
- **Contexto:**
  - `Metric.value: float` no representa observaciones categóricas ni la disponibilidad;
  - no distingue campo, laboratorio, interpretación de Google, etc.
- **Decisión** (H-4 aprobada **con precisión**):
  - `Observation` es la abstracción general de medición u observación, con al menos `measurement_kind`, `value` (`JsonValue | None`), `unit`, `period`/`observed_at`, `availability`, `subject` y `provenance`;
  - **`Metric` no se elimina.** Se conserva como concepto semántico o especializado (medición numérica con significado y unidad definidos) cuando proceda.
  - El mecanismo concreto (especialización de `Observation`, vista tipada o catálogo de métricas) se decide al implementar `Observation`, sin eliminación ciega de `Metric`.
- **Alternativas descartadas:**
  - sustituir `Metric` por completo (propuesta original, precisada en la revisión);
  - modelos separados por tipo (`CrawlObservation`, `LogObservation`, `PerformanceObservation`).
- **Consecuencias:** `measurement_kind` obligatorio; prohibido comparar campo con laboratorio sin declararlo.
- **Compatibilidad con Fase 0:** a determinar al implementarla (el objetivo es no romper `Metric`).

### ADR-030 (P06) — Modelo SERP
- **Contexto:** una SERP no se puede reducir a keyword + posición.
- **Decisión:**
  - entidades `SearchQuery` (texto normalizado + idioma), `QuerySet` (versionado), `SERP` (instantánea query × contexto × momento) y **`SERPResult`** (término preferido; sustituye a `SERPItem`);
  - las **SERP features** son tipos canónicos de un catálogo + observaciones derivadas, **no** entidades independientes.
- **Alternativas descartadas:**
  - `SERPFeature` como entidad;
  - SERP como observación plana.
- **Consecuencias:** se conserva el contexto completo (`SEARCH_INTELLIGENCE.md` §4–§5).
- **Compatibilidad con Fase 0:** aditiva.

### ADR-031 (P07) — Competidores declarados frente a observados
- **Contexto:** que un dominio aparezca en una SERP no lo convierte en competidor.
- **Decisión:**
  - `DeclaredCompetitor` (afirmación del cliente) frente a `CompetitorCandidate` (observación);
  - se recogen señales (`appearance_count`, `query_count`, overlap, posiciones, intención, features, dominio, entidad);
  - **no se fijan umbrales productivos de clasificación**: se validarán con experimentos, gold sets, revisión humana y evidencia suficiente;
  - nunca clasificación automática; un dominio que aparece una vez nunca es competidor.
- **Alternativas descartadas:**
  - modelo único `Competitor`;
  - clasificación automática.
- **Consecuencias:** los umbrales de detección son parámetros experimentales sin valores por defecto productivos.
- **Compatibilidad con Fase 0:** aditiva.

### ADR-032 (P08) — Almacenamiento columnar: **DIFERIDA**
- **Contexto:** el volumen previsto (GSC, SERPs, crawls) no escala con un JSONL por entidad.
- **Decisión:** **diferida**.
  - No se introducen Parquet, DuckDB, pyarrow ni almacenamiento columnar.
  - Se mantiene JSONL para objetos y revisiones (append-only) y el raw organizado por adquisición.
  - Se revisará cuando haya volumen real y patrones de acceso que lo justifiquen.
- **Consecuencias:** riesgo de escala aceptado conscientemente (deuda técnica).
- **Compatibilidad con Fase 0:** sin cambios.

### ADR-033 — Semántica de Source y ubicación del raw (cierra C-1 y C-2; migración derivada de la Fase 0)
- **Problema:** al cerrar la Fase 1A aparecieron dos contradicciones entre el diseño aprobado y el código de la Fase 0.
  - **C-1:** el raw se guardaba en `runs/<run_id>/raw/`, pero ADR-025 establece que el raw pertenece a una Collection y que Run es solo análisis.
  - **C-2:** la entidad `Source` de la Fase 0 era en realidad un artefacto raw (`raw_location`, `raw_hash`, `collected_at`, `run_id`), mientras ADR-025 fija que Source es el proveedor. `source_id` significaba "fichero raw" en todo el código.
- **Alternativas consideradas:**
  - C-1: (a) `collections/<collection_id>/raw/`; (b) mantener `runs/<run_id>/raw/` y referenciar el raw lógicamente desde la collection (**descartada**: solución híbrida, el raw quedaría atado físicamente al primer run que lo usa).
  - C-2: (a) mover los campos físicos a `RawArtifact` y dejar Source solo como id de catálogo; (b) `Source` como entidad persistida del proveedor (**elegida**); mantener la doble semántica por compatibilidad (**descartada**).
- **Decisión:**
  - **C-1:** el raw vive en `data/<project_id>/collections/<collection_id>/raw/<sha256><ext>`. `runs/<run_id>/` contiene solo el estado del análisis (`state.json`). Una collection alimenta varios runs sin duplicar el raw.
  - **C-2:** `Source` es una **entidad persistida del proveedor** (`id` = slug de catálogo, p. ej. `gsc`, `screaming_frog`, `dataforseo`; `name`; `source_type`; `description`; `metadata`).
  - Los campos físicos salen de `Source` y pasan a la nueva entidad **`RawArtifact`**: `raw_location`, `raw_hash`, `collected_at` → `acquired_at`, `run_id` → `collection_id`, `type` → pasa al proveedor como `source_type`, `name`/`version` → `original_name` en el raw y `name` en el proveedor, más `content_type` y `size_bytes`.
  - **`source_id` significa siempre "proveedor"** (`Source.id`) en todo el sistema. Para el raw concreto se usa `raw_artifact_id`; para la adquisición, `collection_id`.
  - Traza: `source_id` → `collection_id` → `raw_artifact_id`.
- **Relación con Collection:** una `Collection` (entidad mínima: `id`, `project_id`, `source_id`, `capability_id`, `requested_at`, `request`, `metadata`) agrupa los `RawArtifact` de una adquisición. Estado, cobertura, intentos, fingerprint e `import_metadata` se añaden en la Fase 1B.1.
- **Relación con RawArtifact:** pertenece a una sola collection (`collection_id`), repite su `source_id`, y su provenance lleva `collection_ids` y `raw_artifact_ids` **sin `run_id`** (validado en el modelo).
- **Relación con Run:** un Run no posee raw. Los objetos de análisis (`Metric`, `Evidence`, `Finding`) llevan `provenance.run_id` obligatorio más las `collection_ids` y `raw_artifact_ids` que consumen. Los datos normalizados (`SearchPerformance`, `AnalyticsData`) son de adquisición y **no** llevan run (validado en el modelo). `consumed_collection_ids` en `Run` sigue en el alcance de la 1B.1.
- **Nota posterior (ADR-034):** estado, intentos y fingerprint de `Collection` implementados en la 1B.1; cobertura, `import_metadata` y `Run.consumed_collection_ids` diferidos.
- **Consecuencias:**
  - `Provenance` gana `collection_ids` y `raw_artifact_ids`, y `run_id` pasa a opcional (implementación parcial de ADR-026, la estrictamente necesaria para esta migración);
  - `AuditReport` fija `source_ids` (proveedores), `collection_ids` y `raw_artifact_ids`;
  - el `ReportAssembler` comprueba el linaje de adquisición completo;
  - los normalizados, `Page` y `AIVisibilityObservation` ganan `raw_artifact_id`; `Evidence` gana `raw_artifact_id` opcional (nota posterior: `Page` sustituido por `HtmlDocument` en ADR-036);
  - `WorkflowState.available_source_ids` → `available_collection_ids`;
  - `Collector.collect(project, collection) -> list[RawArtifact]`; `Normalizer.normalize(artifact: RawArtifact)`;
  - `ingest_file(path, *, collection=...) -> RawArtifact`.
- **Compatibilidad con Fase 0:** **rompe** (nombres y significado de campos, layout de storage, schemas JSON). No hay datos reales que migrar. No se mantiene doble semántica.

### ADR-034 — Infraestructura de adquisición (Fase 1B.1: 1B.1.1–1B.1.3)
- **Contexto:** ADR-025, ADR-026 y ADR-028 fijaron el diseño de `Collection`, su provenance y la semántica de ausencia; ADR-033 implementó solo el contrato mínimo. Al contrastar la especificación de la 1B.1 con ese diseño aparecieron ocho puntos (C-A…C-H) que el usuario decidió antes de implementar.
- **Decisión:**
  - **C-A — Ciclo de vida:** `CollectionStatus = requested, acquiring, complete, partial, failed, not_attempted`. Transiciones: `requested → acquiring | not_attempted`; `acquiring → acquiring | complete | partial | failed`. Los estados terminales son definitivos. **No existe `EMPTY`**: una respuesta vacía es `complete` con un intento `ok_empty`. Se mantiene la terminología de ADR-028 (`complete`, no `succeeded`).
  - **C-B — Sin provenance en `Collection`** (se mantiene `COLLECTOR_ARCHITECTURE.md` §5.1): la collection es el ancla de la adquisición. El enlace autoritativo es `RawArtifact.collection_id`; `Collection.raw_artifact_ids` es un listado derivado. La coherencia entre ambos se comprueba en storage y en el `ReportAssembler`, no con validación cruzada en el modelo (ADR-020).
  - **C-D — Campos de `Collection` implementados:** `status`, `attempts[]` (`CollectionAttempt`: `attempt`, `at`, `outcome`, `message`), `started_at`, `finished_at`, `request_fingerprint`, `raw_artifact_ids`, además de los de ADR-033. `request` pasa a `dict[str, JsonValue]` (serializable por construcción). **Diferidos:** `mode`, `data_period`, `source_version`, `client_version`, `credential_alias`, `import_metadata`, `cost`, `coverage`/`CoverageReport`, `duplicate_of`. **`DataAvailability` diferida por completo** hasta que exista `Observation`: `CollectionStatus` (adquisición), `AcquisitionOutcome` (intento) y `DataAvailability` (dato) siguen siendo tres capas distintas. *(Enmendado por ADR-040, no implementada: `mode` pasa a ser obligatorio y debe pertenecer a los `modes[]` de su capability; `import_metadata` se activa, obligatorio si y solo si `mode = import_export`; `source_version` y `data_period` **no** se crean como campos (regla de ubicación por modo y derivación); `data_as_of`, `client_version`, `credential_alias`, `cost` y `duplicate_of` siguen diferidos.)*
  - **Reintentos:** son `attempts[]` numerados 1..n dentro de la misma collection; no crean collections nuevas ni cambian su identidad. Sin scheduler, backoff ni políticas de reintento.
  - **C-C — Idempotencia = reconocimiento, no fusión:** `request_fingerprint` = sha256 del JSON canónico de `source_id + capability_id + request` (claves ordenadas, sin timestamps; el proyecto no entra porque se compara dentro del store de un proyecto). El storage ofrece `find_collections_by_fingerprint` y `find_raw_artifacts_by_hash`. **Nunca** se fusionan collections ni `RawArtifact` por compartir fingerprint o hash: igual hash ≠ misma collection. Dentro de una misma collection, los bytes idénticos comparten fichero físico (`<sha256><ext>`) pero cada adquisición tiene su `RawArtifact`. Entre collections no hay deduplicación física. `duplicate_of` queda diferido. *(Enmendado por ADR-040, aceptada el 2026-10-04, no implementada: la huella pasa a ser el
    sha256 del JSON canónico de `source_id + capability_id + mode + request`.)*
  - **Append-only:** la revisión 1 de una collection es `requested`. Cada revisión siguiente es una transición legal, no cambia la identidad de la adquisición (`project_id`, `source_id`, `capability_id`, `requested_at`, `request`, `request_fingerprint`; *enmendado por ADR-040: también `mode` e `import_metadata`*), no cambia `started_at` una vez fijado y solo añade intentos y raws (`check_collection_revision`, aplicada por el storage en cada `put`). Un `RawArtifact` es inmutable (solo revisión 1).
  - **Raw:** se escriben bytes (`ingest_bytes`, `ingest_file`) y se guardan `RawArtifact` solo mientras la collection está `acquiring`. Nombre físico determinista `<sha256><ext>` (extensión del nombre original validada; sin timestamps ni UUID). Escritura atómica (fichero temporal + rename). `raw_hash` es el sha256 de los bytes; `read_raw_bytes` y `put` verifican hash, tamaño y ubicación.
  - **C-H — Aislamiento por proyecto:** no se añade `project_id` a `RawArtifact`; su proyecto es `RawArtifact → collection_id → Collection.project_id`. El storage rechaza guardar o leer una `Collection` de otro proyecto, escribir raw en una collection de otro proyecto o no guardada, y guardar un `RawArtifact` cuya collection no exista en el proyecto o cuyo fichero no esté bajo `collections/<collection_id>/raw/` del proyecto.
  - **C-F — mypy:** los tests nuevos están tipados y dentro de mypy. La exclusión global `^tests/` se sustituye por la lista explícita de los módulos de test heredados.
  - **C-G — Roadmap:** 1B.1 = 1B.1.1 Collection/RawArtifact + 1B.1.2 ciclo de vida + 1B.1.3 storage e idempotencia; después 1B.2 Website/HTTP + native crawler, 1B.3 Screaming Frog, 1B.4 catálogos + contratos de collectors, 1B.5 GSC, 1B.6 GA4, 1B.7 CrUX…
- **Alternativas descartadas:** estado `EMPTY` (mezcla estado y resultado); `provenance` en `Collection` (duplica `source_id` y `collection_id` y se desincroniza de `raw_artifact_ids`); `project_id` en `RawArtifact` (redundante); fusionar collections o raws por hash; almacén de raw direccionado por contenido y compartido entre collections (es la solución híbrida descartada en ADR-033).
- **Consecuencias:**
  - nuevos `CollectionStatus`, `AcquisitionOutcome` y `CollectionAttempt` (schema `CollectionAttempt.schema.json`); cambia `Collection.schema.json`;
  - el storage gana `ingest_bytes`, `read_raw_bytes`, `raw_artifacts_of`, `find_collections_by_fingerprint`, `find_raw_artifacts_by_hash`, `iter_latest` y los errores `ProjectIsolationError`, `LifecycleError`, `IntegrityError` (subclases de `StorageError`);
  - el `ReportAssembler` comprueba que un `RawArtifact` del manifiesto está listado por su collection cuando esta está en estado terminal;
  - el vertical slice recorre `requested → acquiring → complete`.
  - OI-003 sigue **parcialmente implementado**: falta `Run.consumed_collection_ids`, que llegará con la infraestructura de análisis correspondiente.
- **Compatibilidad:** rompe la creación de raw fuera del ciclo de vida (un `RawArtifact` ya no se puede guardar sin collection `acquiring` y fichero en su sitio) y cambia el schema de `Collection`. No hay datos reales que migrar.

### ADR-035 — Website/HTTP + native crawler: contrato mínimo de collector, semántica HTTP y cobertura (Fase 1B.2)
- **Contexto:** primer collector real. El análisis previo (K-1…K-6, N-1…N-5) encontró que el protocolo `Collector` no puede registrar ciclo de vida ni cobertura, que un crawl necesita robots y sitemaps dentro de su adquisición, que ADR-028 no distingue "respuesta HTTP del sitio" de "fallo de adquisición", que `CoverageReport` estaba diferido, que `SourceType` no tiene `website` y que los modelos normalizados de crawl dependen de D-1. El usuario decidió cada punto antes de implementar.
- **Decisión:**
  - **K-1 — Contrato mínimo:** `HttpTransport` (Protocol) con implementación real (`StdlibHttpTransport`, `http.client`) y de fixture (`FakeTransport`); `AcquisitionRunner` genérico lleva el ciclo de vida (`requested → acquiring → intento + cobertura + raws → terminal`). Un collector solo implementa `AcquisitionTask.acquire` y escribe raws por un `RawSink`. `protocols.Collector` no cambia (`NativeCrawler.collect` lo cumple). La 1B.4 generalizará este contrato sin romperlo.
  - **K-2 — Robots y sitemaps del crawl:** se guardan como RawArtifacts **dentro** de la collection `crawl.page_inventory`. `crawl.robots` y `crawl.sitemap` siguen existiendo para adquisiciones independientes. Sin dependencias entre collections.
  - **K-3 — Semántica HTTP:** en `http.*` y `crawl.*` todo estado HTTP recibido (200, 301, 404, 500…) es un **dato**. `AcquisitionOutcome` solo representa fallos de transporte: `timeout`; `source_unavailable` para DNS, conexión y TLS; `malformed_response` si la respuesta HTTP no se puede parsear. Las URLs no pedidas por política son **unidades omitidas** en la cobertura. El enum `AcquisitionOutcome` no se amplía. `transport failure ≠ HTTP response ≠ policy skip`.
  - **K-4 — `CoverageReport` activado** (infraestructura genérica, no SEO): `expected_units` (`None` = desconocido), `obtained_units`, `failed_units[]` (`FailedUnit`: `unit`, `outcome` no exitoso, `message`), `skipped_units[]` (`SkippedUnit`: `unit`, `reason`), `truncated` + `truncation_reason`, `known_gaps[]`. `SkipReason` = `robots_disallowed`, `out_of_scope`, `max_pages`, `max_depth`, `duplicate`. `Collection.coverage` se fija antes del estado terminal; una collection `complete` no puede estar truncada ni tener unidades fallidas.
  - **K-5 — Una sola Source `native_crawler`** (`SourceType.CRAWLER`) con las capabilities `http.page_fetch`, `crawl.page_inventory`, `crawl.robots`, `crawl.sitemap`. No se añade `SourceType.WEBSITE`.
  - **K-6 — Solo adquisición:** ni `Observation`, ni `CrawlResource`, ni `Page`/`LinkEdge` normalizados, ni normalizers. **D-1 sigue abierta** hasta antes de la 1B.3. (Nota posterior: D-1 decidida en ADR-036.)
  - **N-1 — Raw de un intercambio HTTP = dos RawArtifacts:** el **cuerpo** (byte-exacto tras el transfer decoding de HTTP/1.1, sin content decoding) y un **sobre JSON** (`requested_url`, `method`, `user_agent`, `request_headers`, `status_code`, `reason_phrase`, `http_version`, `headers`, `location`, `content_encoding`, `acquired_at`, `timing`, `body_sha256`, `body_size`, `truncated`, `transport`, `fidelity`). El sobre referencia el cuerpo solo por hash. Byte-exacto: cuerpo y `status_code`. Observado por la librería: `reason_phrase`, `http_version`, `headers` (ISO-8859-1, recortados; orden y repeticiones conservados). Observado por el toolkit: tiempos. Sin `application/http` reconstruido ni WARC.
  - **N-2 — Política por defecto, configurable y dentro del `request`** (y por tanto del `request_fingerprint`): 1 petición/s por host; `max_pages` 500; `max_depth` 5; timeout 10 s; cuerpo máximo 5 MB; 10 redirecciones. Alcance = hosts del `project.domain` (el dominio y su gemelo `www.`); las URLs externas se registran como omitidas (`out_of_scope`) y nunca se piden. robots.txt obligatorio, sin opción para desactivarlo. UA identificable (`agentic-seo-toolkit/<versión>`). `Crawl-delay` se respeta si es mayor que el intervalo.
  - **N-3 — Solo stdlib:** `http.client`/`urllib.parse`, `html.parser`, `xml.etree`, `gzip`/`zlib`. Sin requests, httpx, urllib3, aiohttp, bs4, lxml ni html5lib (contrato de import-linter). Matcher de robots propio, conforme a RFC 9309 y cubierto por tests.
  - **N-4 — Extracción de enlaces en el collector** solo para construir la frontera. Los `LinkEdge` normalizados los derivará un normalizer futuro desde el raw.
  - **N-5 — Subpaquete `agentic_seo.web`:** funciones puras (URLs, robots, enlaces, sitemaps, decodificación acotada). No importa ningún otro subpaquete (contrato de import-linter) ni LLM ni SDK de Google.
  - **T-17:** la suite bloquea sockets y DNS (`RuntimeError`, no `OSError`, para que un transporte no lo confunda con un fallo de transporte). El único test con red real está marcado `network` y se salta salvo `AGENTIC_SEO_NETWORK_TESTS=1`.
- **Decisiones de implementación (dentro de lo aprobado):**
  - `max_pages` cuenta toda petición que no sea robots.txt (páginas, saltos de redirección, sitemaps). Alcanzarlo **trunca** (`truncation_reason = "max_pages"`) → `partial`, según §6.1. `max_depth` es un límite del alcance pedido: sus omisiones no truncan.
  - Profundidad: URL inicial = 0; enlace = +1; el destino de una redirección hereda la profundidad; las URLs de sitemap tienen profundidad 0.
  - Redirecciones: el transporte no las sigue; el crawler encola el `Location` (cada salto es un intercambio propio). Si una cadena supera `max_redirects`, el destino no se pide y se anota en `known_gaps`: no hay `SkipReason` para ello.
  - robots.txt: 2xx → reglas; 4xx → todo permitido **salvo 429**, tratado como inalcanzable (conservador); 5xx o sin respuesta → todo prohibido; hasta 5 redirecciones (RFC 9309), y más → no disponible. Una redirección de robots.txt fuera del alcance no se sigue y se trata como inalcanzable (no se piden URLs externas).
  - Percent-encoding en robots.txt: ver **Decisión 7** abajo.
  - Duplicados: se registra como `duplicate` una variante escrita de forma distinta (sin fragmento) cuya forma normalizada ya estaba en la frontera, una vez por variante. Las repeticiones exactas no se registran.
  - Enlaces seguidos: `<a>`, `<area>`, `<link rel=canonical|alternate|next|prev>`. `rel=nofollow`, meta robots y `X-Robots-Tag` **no** limitan la frontera: robots.txt es el único control de acceso aprobado.
  - Resultado del intento: `ok` si se obtuvo al menos una respuesta; si no, el primer fallo de transporte; `ok_empty` si todo se omitió por política. Estado terminal: `complete` / `partial` / `failed` según resultado y cobertura (`terminal_status`).
  - `ingest_bytes` gana `suffix`, `acquired_at` y `metadata` (ampliación mínima del storage). `RawArtifact.metadata` de los raws HTTP: `http_role` (`body` / `envelope`), `role` (`robots` / `page` / `sitemap`) y `url`.
  - Si una tarea lanza una excepción inesperada, la collection queda `acquiring` (inacabada a la vista) y la excepción se propaga.
- **Aprobación de las decisiones de implementación:** el usuario aprobó las seis anteriores (redirecciones → `known_gaps`; `nofollow`, meta robots y `X-Robots-Tag` no limitan la frontera y quedan en el raw para los normalizers; robots.txt 429 → inalcanzable; redirección de robots.txt fuera del alcance → no se sigue; `max_pages` trunca y `max_depth` es límite de alcance; alcance por defecto = dominio + `www.`) y, tras corregirla, la **Decisión 7**.
- **Decisión 7 — Percent-encoding y caracteres especiales en robots.txt** (opción A aprobada):
  - *Corrección del registro:* la primera versión de esta decisión afirmaba que decodificar los escapes de caracteres no reservados "se apartaba" de RFC 9309. **Era falso**: es lo que exige el RFC. Al verificarlo contra los ejemplos del RFC aparecieron tres divergencias reales y **permisivas**: el crawler habría pedido URLs prohibidas. Estaban en los caracteres reservados y se han corregido.
  - **RFC 9309 → requisito normativo:**
    - §2.2.2: *"Octets in the URI and robots.txt paths outside the range of the ASCII coded character set, and those in the reserved range defined by [RFC3986], MUST be percent-encoded … prior to comparison."*
    - §2.2.2: *"If a percent-encoded ASCII octet is encountered in the URI, it MUST be unencoded prior to comparison, unless it is a reserved character in the URI … or the character is outside the unreserved character range."*
    - Tabla de §2.2.2: `/foo/bar?baz=quz` → igual; `/foo/bar?baz=https://foo.bar` → `/foo/bar?baz=https%3A%2F%2Ffoo.bar`; `/foo/bar/ツ` → `/foo/bar/%E3%83%84`; `/foo/bar/%E3%83%84` → igual; `/foo/bar/%62%61%7A` → `/foo/bar/baz`.
    - §2.2.3: `*` y `$` son especiales en las reglas; para casarlos literalmente se usa `%2A` y `%24` (`/path/file-with-a-%2A.html` ↔ `…/file-with-a-*.html`; `/path/foo-%24` ↔ `…/foo-$`).
  - **Interpretación de implementación → cómo lo implementamos** (`web.robots.canonical_robots_path`, una forma canónica aplicada a la regla y a la URI):
    1. no ASCII → escapes UTF-8; hexadecimal en mayúsculas; escapes de no reservados decodificados. *Sigue el RFC.* Extensión nuestra: la decodificación se aplica también a la regla, para que una regla escrita con escapes (fila 5) case con la URI decodificada;
    2. los escapes de reservados se conservan (`%2F` en una ruta no es `/`). *Sigue el RFC;*
    3. en la URI, `*` → `%2A` y `$` → `%24`; en la regla, `*` es comodín, el `$` final es ancla y cualquier otro `$` pasa a `%24`; por tanto `%2A`/`%24` en una regla son siempre literales. *Sigue §2.2.3;*
    4. **interpretación nuestra, no cita literal del RFC:** en la query (tras el primer `?`) se codifican en ambos lados los delimitadores generales `:` `/` `?` `@` `[` `]`, y se dejan intactos `=`, `&`, `;` y el resto de subdelimitadores. El texto del RFC dice que los reservados se codifican, pero su propia tabla deja sin codificar el `/` de la ruta, el primer `?` y `=`. Esta es la regla más estrecha que encontramos que reproduce las cinco filas sin romper `?a=b&c=d`. **Consecuencia documentada:** una regla no casa con un `/` literal dentro de un valor de query (`/*/x` no casa con `/a?next=/x`).
    - "Coincidencia más larga" (*most octets*) se mide sobre la regla canónica.
  - **Tests → evidencia verificable:**
    - `tests/test_web.py::test_rfc9309_percent_encoding_and_special_characters`: 32 casos × `allow`/`disallow`. Cubre las cinco filas de §2.2.2, los ejemplos de §2.2.3, `%2A`/`%24` como literales, `*`/`$` como comodín y ancla, escapes de reservados en la ruta, la estructura de query (`?a=b&c=d`, `;`, orden de parámetros, `?sessionid=`) y la consecuencia de la interpretación de query.
    - `tests/test_web.py::test_canonical_robots_path`: la forma canónica, caso a caso.
    - `tests/test_native_crawler.py::test_crawler_obeys_rfc9309_literal_special_characters`: de extremo a extremo; el crawler no pide ninguna de las tres URLs antes divergentes.
    - Verificado además ejecutando estos tests contra el comportamiento anterior: fallan 11. Son los 3 casos divergentes en `allow` y `disallow`, la fila 2 en sentido inverso, la consecuencia de query y el test de extremo a extremo.
- **Alternativas descartadas:** ver K-1…K-6 y N-1…N-5 en el análisis de la 1B.2 (adelantar la 1B.4; collections dependientes; `blocked_by_policy`; cobertura sin tipo en `metadata`; dos Sources; decidir D-1 ahora; `application/http` o WARC; httpx; extracción de enlaces en un normalizer).
- **Consecuencias:**
  - modelos: `CoverageReport`, `FailedUnit`, `SkippedUnit`, `SkipReason`; `Collection.coverage` y `Collection.set_coverage()`; schemas nuevos y `Collection.schema.json` cambiado;
  - `collectors/` deja de estar vacío (`http_transport`, `clock`, `runner`, `native_crawler`);
  - import-linter pasa de 6 a 8 contratos (`web` independiente; solo stdlib para HTTP/HTML);
  - la matriz de fuentes fusiona "Website/HTTP" y "Native crawler" en la Source `native_crawler`.
- **Compatibilidad:** aditiva. `Collection` gana un campo opcional; el vertical slice no cambia.

### ADR-036 — Modelo normalizado de crawl (D-1) (Fase 1B.3a)
- **Estado:** aceptada con enmienda (I-12) e implementada en la 1B.3a.
- **Contexto:** la 1B.2 guarda el RAW del crawler nativo (sobre + cuerpo por intercambio, para cualquier estado HTTP); la 1B.3b añadirá el RAW de Screaming Frog (una fila CSV por URL). El único modelo de crawl, `Page`, era anterior a la arquitectura de adquisición: mezclaba hechos del documento con juicios de análisis (`indexable`) y agregados de todo el crawl (`internal_links_in`), no tenía `provenance` y no podía representar redirecciones, errores, recursos no HTML ni filas sin respuesta.
- **Problema:** definir entidades normalizadas de crawl independientes de la fuente, la frontera RAW → NORMALIZED → ANALYSIS, y su identidad, provenance y semántica de ausencia, sin implementar antes de tiempo `Observation`/`DataAvailability` ni cambiar el contrato genérico `Normalizer`.
- **Restricciones:** ADR-026/033 (provenance de adquisición, `run_id = None`); ADR-028 (vocabulario de disponibilidad; `DataAvailability` diferida); ADR-029 (`Observation` diferida, `Metric` se conserva); ADR-032 (un fichero por entidad); ADR-034 (mismo hash ≠ misma collection); ADR-035 K-3/K-4/N-1/N-4; contrato genérico `Normalizer` = un raw de entrada; la 1B.4 decide los contratos generales.
- **Opciones consideradas:**
  - modelo: A jerarquía de tipos; B `Page` como entidad principal; **C composición por nivel de observación**; D solo `Observation`; E `HttpExchange` como entidad;
  - existencia del documento: H1 condicionada a 2xx; **H2 condicionada a la representación**; H3 con content sniffing;
  - frontera del normalizer: A cambiar el contrato genérico ahora; **B frontera específica del crawl**;
  - ausencia: S1 `DataAvailability` ahora; S2 declaración libre; **S3 mapa `unavailable`**; S4 contrato estático por normalizer;
  - `LinkEdge`: L1 modelo persistido; **L2 estructura interna de análisis**.
- **Decisión:** alternativa C.
  - `CrawlResource` (entidad): lo que **una fuente** informó sobre **una URL** en **una adquisición** (una Collection). Contiene `HttpResponseFacts` (value object; `None` solo si la fuente misma informa la URL sin respuesta), `document_status` y `unavailable`.
  - `HtmlDocument` (entidad, 0..1 por recurso): una representación HTML extraída del recurso, con `Link[]` (value objects).
  - `LinkEdge`: estructura interna de análisis, construida en memoria dentro de un Run; **no se persiste**. Sus salidas persistentes son `Metric`, `Evidence` y `Finding`.
  - `Page`: **el modelo `Page` actual queda sustituido por `HtmlDocument` para los snapshots de crawl; `Page` queda sin definir y reservado como concepto de dominio futuro.** El modelo actual se ha eliminado (no había datos); no se diseña un `Page` nuevo.
- **Sub-decisiones:**
  - **D-1a** forma del modelo: C.
  - **D-1b** `Page` sustituido, como se indica arriba.
  - **D-1c** `Link` como value objects dentro de `HtmlDocument`. El contenedor para exports de enlaces sin documento (Screaming Frog All Inlinks/Outlinks) se decide cuando se verifique su formato.
  - **D-1d** frontera de normalización específica del crawl: `resolve_exchanges` (empareja sobre + cuerpo) → `HttpExchangeNormalizer.normalize_exchange` → objetos normalizados. El contrato genérico `Normalizer` no cambia hasta la 1B.4. Los bytes se leen solo con `read_raw_bytes`. *(Sustituida por ADR-041, aceptada el 2026-10-04, no implementada: contrato por Collection `protocols.CollectionNormalizer` + `NormalizationDriver` genérico; se retira `protocols.Normalizer`; el driver escribe objetos, índices y `NormalizationOutcome`.)*
  - **D-1e** contrato de ausencia: un campo que no aparece en `unavailable` es autoritativo (`None`/`[]` = ausencia observada). `not_supported`: la fuente nunca lo da (valor vacío obligatorio). `not_available` + motivo (`body_truncated`, `body_undecodable`, `source_truncated`, `feature_disabled`): la fuente podría darlo, pero esta adquisición no permite conocer el valor completo (los escalares deben ser `None`; las listas son cotas inferiores). Son exactamente dos valores de ADR-028 con su significado aprobado; **no** es `DataAvailability`. *(Enmendado por ADR-039: tercer nivel `mapping_unverified`; un campo en `unavailable` es no autoritativo por uno de tres motivos.)*
  - **D-1f** columnas de cola larga de Screaming Frog: solo RAW en la 1B.3b (pendiente de confirmar al abrirla).
  - **D-1g** identidad determinista; entidades inmutables (solo revisión 1); persistencia idempotente → ADR-037.
  - **D-1h** las interpretaciones de la fuente (Indexability de Screaming Frog, agregados) nunca son hechos normalizados.
  - **D-1i** terminología de URL:
    - **URL raw** = tal como la dio la fuente;
    - **URL normalizada** = salida de `web.urls.normalize_url`, clave técnica de cruce y deduplicación;
    - **URL canónica** = solo la señal SEO `rel=canonical` (`HtmlDocument.canonicals`, entradas de `HttpResponseFacts.link_header`).
  - **D-1j** existencia del documento: un `HtmlDocument` existe si y solo si la fuente da una representación HTML. En el crawler nativo: cuerpo no vacío, media type HTML **declarado** (`text/html`, `application/xhtml+xml`) y `Content-Encoding` decodificable. **No depende del estado HTTP** (un 404, 410 o 500 con cuerpo HTML tiene documento). Sin content sniffing. `document_status` explica todos los casos: `extracted`, `not_html`, `media_type_undeclared`, `no_body`, `undecodable`, `not_supported`.
- **Enmienda aprobada (I-12, determinismo):**
  - mismo raw + misma versión del normalizer + mismo localizador → misma identidad determinista y mismo payload normalizado y linaje de provenance;
  - `TransformationStep.step_id` es determinista, derivado de la identidad del normalizer, su versión, el raw ancla y el localizador;
  - `TransformationStep.parameters` es determinista (constantes declaradas);
  - `executed_at` es metadato de ejecución y **no** participa en la igualdad del contenido normalizado ni en la identidad determinista;
  - **ningún timestamp, identificador aleatorio, orden no determinista, estado de entorno no declarado ni estado externo no declarado puede influir en la normalización determinista.**
- **Invariantes:**
  - **I-1** el RAW es la fuente de verdad: todo objeto normalizado se puede recalcular desde sus RawArtifacts; solo se leen por la vía verificada.
  - **I-2** URL normalizada ≠ URL canónica; "canonical" solo nombra la señal `rel=canonical`.
  - **I-3** los objetos normalizados son de adquisición: `run_id = None`; citan su propia collection y solo raws de ella.
  - **I-4** estado HTTP ≠ representación: `HtmlDocument` depende de la representación, no del estado.
  - **I-5** un estado recibido es un dato (`HttpResponseFacts`).
  - **I-6** las URLs omitidas o fallidas del crawler nativo existen solo en la cobertura; `response = None` solo cuando una fuente informa la URL como recurso sin respuesta.
  - **I-7** sin vacíos falsos: lo que la fuente no da o no pudo obtener figura en `unavailable`.
  - **I-8** nada de análisis en NORMALIZED (ni indexabilidad, ni inlinks, ni conteos, ni duplicados).
  - **I-9** `LinkEdge` y los agregados se derivan dentro de un Run y no se persisten como hechos.
  - **I-10** los `Link` nativos = `extract_links` + `normalize_url` del cuerpo, para cualquier estado. En 2xx coinciden con los candidatos de la frontera del crawler.
  - **I-11** no se fusionan objetos porque coincidan la URL o el hash.
  - **I-12** determinismo (enmendada, arriba).
  - **I-13** un intercambio nativo es el único par (sobre, cuerpo) de una collection con igual `metadata.url`, `metadata.role` y `body_sha256`; si no, error de integridad. *(Enmendada por ADR-041, aceptada el 2026-10-04, no implementada: la regla de emparejamiento no cambia; su incumplimiento descarta la unidad — `unit_incomplete` si falta una parte, `unit_ambiguous` si hay varios candidatos — en lugar de abortar la Collection.)*
  - **I-14** equivalencia entre fuentes solo si se cumplen todas estas condiciones:
    - misma URL normalizada;
    - campo autoritativo en ambas (prefijo si una trunca la lista);
    - observación directa, no un cálculo de la fuente;
    - mismo `render_mode`;
    - mismas condiciones de observación;
    - campo no volátil;
    - misma normalización del valor;
    - para la profundidad, misma `depth_semantics`.

    Es invariante solo sobre fixtures sintéticos controlados; en datos reales es una comparación diagnóstica.
- **Consecuencias:**
  - modelos nuevos: `CrawlResource`, `HtmlDocument`, y los value objects `HttpResponseFacts`, `FieldUnavailability`, `UrlReference`, `RobotsDirectives`, `LinkHeaderEntry`, `Heading`, `HreflangAlternate`, `Link`; enums `CrawlRole`, `DocumentStatus`, `RenderMode`, `Unavailability`, `UnavailableReason`;
  - se elimina el modelo `Page` (y su schema y su factory); el nombre queda reservado;
  - `web` gana `html.py` (extracción del documento) y `http_headers.py`; el extractor de enlaces (`web.links`) añade el texto ancla sin cambiar lo que usa la frontera;
  - `normalizers/http_exchange.py`: resolver, normalizer y `normalize_collection`;
  - el crawler nativo no registra la profundidad en el RAW, así que su `discovery_depth` es `not_supported`;
  - pendiente (no bloquea): renombrar `canonical_robots_path` (no es una URL, pero usa la palabra "canonical").
- **Pruebas:** `tests/test_crawl_normalization.py`, `tests/test_web_html.py`, `tests/test_storage_idempotency.py` (ver ADR-037).
- **Preguntas abiertas (1B.3b):** verificación V1–V15 del export de Screaming Frog; activación de `Collection.import_metadata`; D-1f; alcance de los exports de enlaces (D-1c).
- **Enmienda A2 (revisión de Screaming Frog, Round 3; aprobada por el usuario — PD-1, PD-2, PD-3). Implementación: pendiente, NO autorizada.** Detalle y evidencia: `specifications/SF_INTEGRATION.md` §19, §22, §33.
  - **A2.1 — `configuration_unknown`:** nuevo **motivo** de `not_available` (no es un nivel nuevo de `Unavailability`). Significa: la fuente puede dar el campo, pero no se sabe si la extracción estaba activa en esta adquisición. Reglas de no sustitución:
    - `feature_disabled` exige una configuración **conocida** que desactiva la extracción; no sustituye a `configuration_unknown`;
    - `not_supported` significa que la fuente no provee el campo con la semántica canónica; no sustituye a `configuration_unknown`;
    - la ausencia observada (campo fuera de `unavailable`) exige capacidad **y** configuración conocidas;
    - un elemento presente y vacío (`observed_empty`) es un **valor** (`""`), no un estado de disponibilidad.
    - El enum `UnavailableReason` del código **todavía no** tiene este valor: se añadirá solo cuando se autorice la implementación.
  - **A2.2 — Estado de mapeo ≠ ausencia:** "la fuente dio el dato y está en el RAW, pero su mapeo canónico no está verificado" es un estado de **verificación/mapeo**, no de ausencia, y no se representa con `not_available` ni `not_supported`. **Representación: BLOCKED (OD-12).** Conflicto registrado con D-1e: hoy un campo fuera de `unavailable` es autoritativo (ausencia observada) y todo lo que va en `unavailable` es ausencia; ninguna de las dos opciones describe este estado. Hasta decidirlo, **ningún normalizer** puede emitir objetos con campos en ese estado. → **Representación decidida en ADR-039** (nivel `mapping_unverified`; implementación no autorizada).
  - **A2.3 — Encabezados y listas truncadas por la fuente (aclara D-1e e I-14):**
    - **`HtmlDocument.headings[]` es NORMALIZED** y es la representación **canónica** de la estructura H1–H6 del documento: todos los encabezados, en orden documental, con su nivel y su texto (los vacíos incluidos). Es la base sobre la que el Toolkit audita la **existencia, cantidad, orden y jerarquía** de H1–H6 cuando una fuente aporta información suficiente (hoy, el crawler nativo, ADR-036).
    - Una lista `not_available(source_truncated)` es una cota inferior **en orden documental**, es decir, un **prefijo** de la lista completa. Si la fuente no garantiza esa secuencia, el campo **no se mapea**.
    - Consecuencia para Screaming Frog Internal → All: `H1-1`, `H2-1`, `H2-2`… **permanecen RAW**. Son proyecciones parciales del export (primeras apariciones por nivel), **no** entidades semánticas ni estructurales independientes: no existe un concepto canónico "H1-1" ni "primer H1" separado de `headings[]`. El export no garantiza la secuencia completa y ordenada, así que **no** se mapea a `headings[]`; para esa fuente, `headings` es `not_supported`.
  - **A2.4 — Cardinalidad de `HtmlDocument`:** se **confirma** 0..1 por recurso (`document_id_for(resource_id)`) para integraciones de una sola representación (p. ej. Text Only). Antes de integrar rendering, un ADR nuevo deberá distinguir `raw_html` de `rendered_dom` y vincular cada representación renderizada a su ejecución/contexto de rendering. **Sin cambio de modelo ahora.**
  - **Alternativas descartadas:** usar `feature_disabled` o `not_supported` para configuración desconocida (afirmarían algo falso); crear un nivel nuevo de `Unavailability` para `configuration_unknown` (duplica la estructura: es un motivo, no un nivel; no aplica a `mapping_unverified`, ver ADR-039); mapear columnas por nivel a `headings` con `source_truncated` (inventaría un orden); cambiar ya la cardinalidad (sin necesidad hasta el rendering).
  - **Consecuencias:** la especificación de SF queda sin bloqueo de ausencia por configuración; queda bloqueada por A2.2 (OD-12) para los campos con mapeo no verificado.

### ADR-037 — Escritura idempotente en storage (`put_idempotent`) (Fase 1B.3a)
- **Estado:** aceptada (opción C) e implementada.
- **Contexto:** la normalización determinista (ADR-036, I-12) produce la misma identidad al repetirse. `put()` rechaza una segunda revisión 1 con `RevisionConflictError`, y es un contrato probado (`test_vertical_slice.py`, "revision 1 again").
- **Requisito de dominio:** mismo id determinista + contenido idéntico → no-op; mismo id + contenido distinto → error de integridad; una revisión nueva sigue siendo append-only con las reglas actuales.
- **Opciones:**
  - A, cambiar `put()` para todas las entidades: cambia un contrato probado para todos los llamadores y convierte en silencio un duplicado accidental en no-op;
  - B, idempotencia en el driver de normalización: sin cambios de storage, pero repetida en cada productor y no atómica;
  - **C, operación de storage nueva, explícita y opt-in.**
- **Decisión (C):** `FilesystemRepository.put_idempotent(obj)`, también declarada en `protocols.Repository`:
  1. id desconocido y revisión 1 → `put()` normal (con todas sus comprobaciones);
  2. la revisión ya existe → se revalida la línea JSONL guardada en su modelo Pydantic y se compara con `semantically_equal`: igual → no-op; distinto → `IdempotencyConflictError` (subclase de `IntegrityError`);
  3. `revision == última + 1` → delega en `put()` (append-only intacto);
  4. cualquier otro caso → `RevisionConflictError`, como `put()`.
  - **Igualdad semántica** (`models.provenance.semantically_equal`): igualdad de modelos campo a campo (el orden de claves de un dict no cuenta) que excluye **solo** los metadatos de ejecución declarados en `EXECUTION_METADATA` (hoy, `TransformationStep.executed_at`). Ningún otro campo de provenance se excluye: `step_id`, productor, versión, entradas, salidas y parámetros cuentan.
  - `put()` **no cambia**.
- **Consecuencias:** los productores deterministas (hoy la normalización del crawl) escriben con `put_idempotent`. Un backend futuro debe implementar la misma operación; puede hacerlo de forma atómica (insert condicional).
- **Pruebas:** `tests/test_storage_idempotency.py`, que cubre:
  - los cuatro casos anteriores;
  - que `put()` sigue igual;
  - que solo `executed_at` se ignora;
  - que la línea guardada se revalida;
  - un `RawArtifact` idéntico reescrito tras cerrar su collection: no-op, porque la comparación va antes que las comprobaciones de ciclo de vida.

### ADR-038 — Contexto de importación y cobertura del crawl en fuentes `import_export` (revisión de Screaming Frog, Round 3)
- **Estado:** principios **aceptados** (PD-5, PD-6); **estructura aceptada en la enmienda A1** (OD-1 V2, autorización documental del usuario); implementación **NO autorizada**. OD-9 acotado (registro del rechazo de un import): **cerrado en ADR-039**.
- **Contexto:** un export de una herramienta externa (Screaming Frog 19.8) no se describe a sí mismo: no contiene versión, tipo de export, idioma de la interfaz de SF (que no es el idioma del sitio ni del documento), zona horaria, modo de crawl, modo de rendering, límites ni configuración (`SOURCE_INVENTORY.md` SF-11; `specifications/SF_INTEGRATION.md` §11). ADR-025 previó `import_metadata` en `Collection` y ADR-034 lo difirió. Además, en un import, el estado de la `Collection` y la completitud del crawl que produjo el fichero son cosas distintas.
- **Problema:** sin contexto explícito el dataset se interpreta mal (vacíos, fechas, representación, cobertura); y sin separar "importación completa" de "crawl completo" se emitirían conclusiones de ausencia falsas.
- **Decisión — contexto de importación (PD-5):**
  1. toda `Collection` de modo `import_export` conserva un **contexto de importación explícito** (`import_metadata`, el campo previsto en ADR-025 y diferido en ADR-034);
  2. se distinguen **campo obligatorio** (debe estar presente; su valor puede ser `unknown`) y **valor conocido obligatorio** (presente y distinto de `unknown`);
  3. `unknown` es una declaración explícita; **omitir un campo obligatorio invalida el import**; omitir ≠ `unknown`;
  4. **`unknown` ≠ `false`**: una opción de configuración desconocida nunca se representa como desactivada;
  5. la información necesaria para interpretar o reproducir el dataset no se omite en silencio;
  6. el nombre del fichero y las notas del operador son **informativos** (sin efecto semántico);
  7. la lista de campos y qué valores deben ser conocidos es **específica de cada fuente** y se fija en su especificación (Screaming Frog: `specifications/SF_INTEGRATION.md` §24).
- **Decisión — cobertura (PD-6):**
  1. en un import, `Collection.status` describe la **adquisición/importación del artefacto**, no la completitud del crawl de la herramienta;
  2. la cobertura del crawl es una **dimensión separada**; no se infiere del número de filas;
  3. si no se puede saber si el crawl estaba truncado, se conserva como `unknown` **solo** en el contexto de importación; nunca como `truncated = false`. *(Enmienda A1: se retira la copia a `CoverageReport.known_gaps` que decía la redacción original.)*
  4. ADR-035 K-4 no cambia: el `CoverageReport` de una collection describe **exclusivamente su** adquisición/ingesta y no representa la completitud del crawl de la herramienta;
  5. **Coverage Analysis** (comparar Collections con universos de referencia como sitemap, GSC o SF) es una capacidad **futura de ANALYSIS, no implementada**. Que una URL falte en SF **no** significa que SF debiera haberla rastreado.
- **BLOCKED en la redacción original → resuelto por la enmienda A1:** forma de `import_metadata`, participación en `request_fingerprint`, cita desde la provenance y cobertura del crawl. **Sigue BLOCKED (OD-9 acotado):** en qué fase y dónde se registra el rechazo de un import (esquema no identificado, contexto inválido) y qué estado terminal recibe la Collection. → **Resuelto en ADR-039** (el rechazo es de la interpretación, se registra en `NormalizationOutcome` y la Collection no cambia).
- **Alternativas descartadas:** deducir el contexto del fichero o de su nombre (el export no lo contiene; SF-11); omitir los valores desconocidos (pierde la distinción omitido/desconocido); booleanos con `false` por defecto (convierte "desconocido" en "desactivado"); `Collection.status` = completitud del crawl (no se puede conocer desde el fichero y mezcla dos adquisiciones); fijar `truncated = false` cuando se desconoce; inferir el truncado comparando el número de filas con el límite de URLs.
- **Consecuencias:** ningún import de Screaming Frog puede implementarse sin autorización; los futuros imports (otras herramientas `import_export`) siguen los mismos principios. El normalizer CSV de GSC de la Fase 0 (vertical slice) no cambia.
- **Compatibilidad:** sin cambios de código; `Collection.import_metadata` sigue sin existir en el modelo.
- **Enmienda A1 — Estructura de `import_metadata` y cobertura (OD-1 V2; autorización documental del usuario). Implementación: NO autorizada.** Detalle: `specifications/SF_INTEGRATION.md` §34.
  - **Ubicación:** `Collection.import_metadata`; no en `Source` (proveedor persistente) ni en `RawArtifact` (bytes). Solo `export_type` entra además en `request` (y en `request_fingerprint`).
  - **Sobre genérico + catálogo por fuente:** `ImportMetadataEnvelope` (`catalog` con versión, `declared_by`, `notes`, `entries`). Cada entrada está en exactamente uno de `known` | `unknown` | `not_applicable`; `value` y `basis` existen si y solo si es `known`; `basis` ∈ {`declared`, `artifact_verified`} (`known` ≠ verificado; `artifact_verified` exige `evidence` de un RawArtifact de la misma Collection); `not_applicable` exige justificación. A nivel genérico ningún campo de contenido es obligatorio: lo fija el catálogo de cada fuente y export. Sin modelos Pydantic específicos por ahora.
  - **Capas:** `configuration_unknown` es una consecuencia en los datos (ADR-036 A2.1) de una entrada de configuración en `unknown`; `mapping_unverified` pertenece al mapeo (OD-12). Ninguno es estado de una entrada.
  - **Declarado frente a derivado:** nada derivable de forma determinista del RAW se declara (encoding, delimitador, cabeceras y su huella, número de filas, marcas temporales e intervalo observado, hashes, nombre y tipo del fichero, esquema de export y su `ui_language`). Se registra en `TransformationStep.parameters` o en `RawArtifact`.
  - **`ui_language`:** idioma de la interfaz/export de SF; contexto del proceso de importación; se deriva al identificar el esquema del export; no es entrada declarada; **no** es el idioma de la web, del documento ni del contenido y **no** alimenta `HtmlDocument.html_lang` (que sigue siendo exclusivamente `<html lang>`, ADR-036, sin cambios).
  - **Identificación del esquema:** el import se rechaza si las cabeceras no corresponden a un esquema verificado, corresponden a varios con semántica distinta, faltan columnas exigidas, hay columnas no reconocidas o el esquema contradice la versión o el tipo de export declarados. El motivo es que no puede garantizarse la interpretación semántica de las columnas. *(Aclarado por ADR-039: se rechaza la interpretación; la Collection y su RAW no cambian.)*
  - **Sin inferencia:** `licence` no infiere `url_limit` ni `rendering_mode`; el número de filas no demuestra truncado; `unknown` ≠ `false`; la ausencia de una columna no implica `feature_disabled`.
  - **Opción A (cobertura):** `CoverageReport` representa exclusivamente la cobertura de adquisición/ingesta; `truncation` permanece en `import_metadata` y no se copia a `CoverageReport.known_gaps`; `known_gaps` no expresa incertidumbre sobre la completitud del crawl; la completitud del crawl pertenece a la futura Coverage Analysis y no se infiere de `Collection.status`, del número de filas, de `truncation` ni del número de URLs importadas.
  - **Inmutabilidad y provenance:** `import_metadata` se fija al crear la Collection y no cambia entre revisiones (una corrección = nueva Collection con los mismos bytes); el paso de normalización registra una huella determinista del sobre y la versión del catálogo.
  - **Alternativas descartadas:** modelo Pydantic por fuente; estados `configuration_unknown` o `mapping_unverified` en la metadata; declarar lo derivable; metadata revisable; metadata dentro de `request`; `CoverageReport` como representación de la completitud del crawl (opción B, contradice ADR-035 K-4).
  - **Sigue abierto:** ~~OD-9 acotado~~ (cerrado en ADR-039); A2 (cuándo un fichero de configuración ingerido puede fundamentar `artifact_verified`, V-c); claves del catálogo pendientes de V-b y V-k.

### ADR-039 — Resultado de normalización y estado de mapeo no verificado (cierra OD-9 acotado y OD-12)
- **Estado:** aceptada (decisión del usuario sobre las preguntas P1 y P2 de la revisión de arquitectura de OD-9/OD-12). **Implementación NO autorizada**: no cambia código, modelos, schemas ni tests. *(Nota posterior: su implementación queda autorizada a través de SPEC-PIPE-001, AUTHORIZE del 2026-10-04; todavía no implementada.)*
- **Contexto:** SPEC-SF-001 estaba bloqueada por B-2 (OD-9 acotado: dónde y cuándo se registra el rechazo de un import y qué estado terminal recibe la Collection) y B-3 (OD-12: cómo se representa "mapeo no verificado", ADR-036 A2.2). Ninguno de los dos problemas es exclusivo de Screaming Frog:
  - el normalizer nativo (`normalize_collection`, ADR-036 D-1d) solo lanza `ExchangeIntegrityError` ante un fallo de integridad, no deja registro y puede dejar escritos objetos de una normalización a medias;
  - hoy una Collection sin normalizar y una normalizada con cero objetos son indistinguibles (riesgo de vacío falso, ADR-036 I-7);
  - los ids normalizados incluyen la versión del normalizer (ADR-037), pero nada registra qué normalizaciones terminaron, y el Run (OI-003: `Run.consumed_collection_ids`, pendiente) necesitará algo que fijar;
  - cualquier import con columnas de semántica no verificada tiene el problema de OD-12.
- **Problema:** registrar el resultado de interpretar el RAW de una Collection (incluido el rechazo de un import) sin tocar la Collection, y representar un campo cuyo dato existe en el RAW pero cuyo mapeo canónico no está verificado sin afirmar ausencia.
- **Restricciones:** ADR-034 (estados terminales definitivos; append-only); ADR-035 K-3 (`AcquisitionOutcome` describe transporte/ingesta, no contenido); ADR-036 D-1d, D-1e, I-1, I-3, I-7, I-12, A2.2; ADR-037 (`put_idempotent`); ADR-038 PD-6 y A1 (`Collection.status` = ingesta del artefacto; `import_metadata` inmutable); contrato `pipeline-layers` de import-linter (un collector no conoce el catálogo de esquemas ni el mapeo).
- **Opciones consideradas:**
  - OD-9: A, rechazo como fallo de adquisición (Collection `failed`/`not_attempted`); B, solo excepción; C, registro de rechazo limitado a imports (`ImportRejection`); D, revisión posterior al estado terminal; **E, registro general y mínimo del resultado de normalización**.
  - OD-12: **1, tercer nivel de `Unavailability`**; 2, campo paralelo `unverified`; 3, solo en `TransformationStep.parameters`; 4, aplazar hasta verificar; 5, motivo nuevo de `not_available`.
- **Decisión — OD-9 (E): `NormalizationOutcome`** (nombre de trabajo; puede ajustarse en la especificación de implementación), para todas las fuentes:
  1. un registro inmutable (solo revisión 1) por combinación (`collection_id`, `normalizer_id`, `normalizer_version`), con id determinista, escrito con `put_idempotent`;
  2. `outcome` ∈ {`normalized`, `rejected`}. `normalized` lleva el recuento de objetos emitidos por tipo (cero es válido). `rejected` lleva códigos de motivo de un conjunto cerrado;
  3. provenance de adquisición (`run_id = None`, `collection_ids`, los `raw_artifact_ids` que cubrió) y un `TransformationStep` determinista (I-12). En imports registra la huella del sobre de `import_metadata`, la versión del catálogo y la huella de cabeceras;
  4. se escribe **después** de todos los objetos de esa normalización. Objetos sin registro = normalización incompleta, no consumible;
  5. un rechazo no produce objetos de evidencia (`CrawlResource`, `HtmlDocument`…): produce solo su registro;
  6. los detalles contienen solo nombres de cabecera, huellas y códigos, nunca valores de datos (`docs/DATA_GOVERNANCE.md`);
  7. **fuera de alcance:** estados "en curso" o "fallido", reintentos y planificación. Una excepción sigue siendo una excepción, y la ausencia de registro significa "sin normalización completada". Qué normalización consume un Run se decide al diseñar el consumo (OI-003), no aquí.
  - **Rechazo en imports:** la validez **estructural** de `import_metadata` es validación del modelo al crear la Collection (un sobre inválido no crea Collection). La conformidad con el catálogo de la fuente y la identificación del esquema (SPEC-SF-001 §34.9) se deciden en la normalización y producen `rejected`. Códigos: las cinco causas de §34.9 más las de conformidad del contexto (campo obligatorio ausente, valor conocido obligatorio en `unknown`). La lista final se fija en la especificación de cada fuente y versión de catálogo.
  - **Collection:** no cambia. Su estado sigue describiendo solo la adquisición/ingesta del artefacto (ADR-038 PD-6): un fichero ingerido cuya interpretación se rechaza deja la Collection `complete`. Los fallos de ingesta (fichero ilegible o vacío) siguen siendo resultados de adquisición.
- **Decisión — OD-12 (1): tercer nivel `mapping_unverified` en `Unavailability`** (usado por `FieldUnavailability`):
  1. significado: la fuente dio el dato, está en el RAW y su mapeo canónico no está verificado. **No es ausencia**;
  2. el valor del campo normalizado es obligatoriamente vacío (`None` o `[]`) y el nivel no lleva `reason`. El RAW conserva la celda;
  3. el estado de mapeo vive en la capa de mapeo: una tabla versionada (esquema de export, columna) → `mapped` | `unverified`. Solo un cambio de especificación o de ADR pasa una columna a `mapped`, con versión nueva del normalizer;
  4. los normalizers que no mapean columnas externas (el crawler nativo) no usan este nivel.
- **Enmiendas a textos existentes:**
  - **ADR-036 D-1e:** un campo que aparece en `unavailable` es **no autoritativo** por uno de tres motivos: `not_supported`, `not_available` + motivo, o `mapping_unverified`. Un campo que no aparece sigue siendo autoritativo (sin cambios). `Unavailability` deja de ser "exactamente dos valores de ADR-028": es la taxonomía de no autoridad de un campo normalizado; no es `DataAvailability`, que sigue diferida (la docstring del enum se ajustará al implementar).
  - **ADR-036 A2, alternativa descartada "crear un nivel nuevo de `Unavailability`":** se refería a `configuration_unknown`, que es un caso de `not_available` (la fuente podría dar el campo) y por eso es un motivo. `mapping_unverified` no es `not_available` (A2.2); dentro de `unavailable` solo cabe como nivel. No hay contradicción.
  - **ADR-038 A1 y SPEC-SF-001 §34.9:** "el import se rechaza" significa que **se rechaza su interpretación** (`NormalizationOutcome` = `rejected`); la Collection y su RAW no cambian. "No produce ningún objeto normalizado" significa que no produce objetos de evidencia.
- **Invariantes:**
  - **I-A** `Collection.status` nunca codifica interpretabilidad ni estado de mapeo.
  - **I-B** un rechazo no produce objetos de evidencia; solo su registro.
  - **I-C** el resultado es función determinista de (bytes RAW, `import_metadata`, normalizer y versión, versión del catálogo).
  - **I-D** un campo `mapping_unverified` está siempre vacío y nunca se lee como ausencia observada.
  - **I-E** `import_metadata` no cambia; una corrección es una Collection nueva con los mismos bytes (ADR-038 A1).
  - **I-F** los detalles de un rechazo no contienen valores de datos de cliente.
  - **I-G** un campo fuera de `unavailable` sigue siendo autoritativo (D-1e).
  - **I-H** los objetos sin `NormalizationOutcome` no se consumen como normalización completada.
- **Alternativas descartadas:**
  - OD-9 A: hace depender un estado terminal inmutable de conocimiento de mapeo mutable, exige al collector el catálogo (contra `pipeline-layers`) y contradice K-3;
  - OD-9 B: no distingue rechazado, vacío y no normalizado (I-7);
  - OD-9 C: resuelve solo los imports y deja sin resolver la deuda del normalizer nativo y el consumo desde el Run, con el mismo coste de modelo;
  - OD-9 D: contradice ADR-034;
  - OD-12 2: dos comprobaciones de autoridad, con riesgo de ausencia falsa;
  - OD-12 3: el objeto se leería como ausencia (I-7);
  - OD-12 4: mantiene el bloqueo indefinidamente;
  - OD-12 5: A2.2 lo descarta (el dato existe en el RAW).
- **Consecuencias (al implementar, no autorizado):** un modelo nuevo; un valor de enum y su validación en `FieldUnavailability`; cambios de schema; los drivers de normalización escriben el registro (el primero, el del crawler nativo); los consumidores (Runs, `ReportAssembler`) comprueban el registro. El contrato genérico `Normalizer` no cambia (ADR-036 D-1d; su generalización es de la 1B.4). **Alineación documental pendiente:** la definición de `malformed_response` en `COLLECTOR_ARCHITECTURE.md` §6.2 ("no cumple el esquema esperado") no se aplica al mapeo del contenido de un import (K-3).
- **Pruebas (al implementar):** un test de contrato por causa de rechazo (solo cabeceras sintéticas); idempotencia del registro; un import rechazado deja cero objetos de evidencia, un registro y la Collection `complete`; provenance y huellas del paso; cada columna mapeada tiene exactamente un estado de mapeo; un campo `mapping_unverified` rechaza cualquier valor; un Run sobre una Collection rechazada informa una limitación y no emite hallazgos de ausencia; regresión: `not_supported`, `not_available` y la salida del normalizer nativo no cambian.
- **Cierra:** OD-9 (acotado) y OD-12; en SPEC-SF-001, B-2 y B-3.
- **Nota posterior (ADR-041, aceptada el 2026-10-04; no implementada):** ampliada sin cambiar sus decisiones. El
  `NormalizationOutcome` añade `objects_digest`, `inputs_digest`, `discarded_units` (con `DiscardReason`) y
  `unverified_fields`; `outcome` sigue siendo `normalized` | `rejected`. La tabla de mapeo por columna se precisa en dos
  niveles y va versionada con el normalizer (no es un catálogo). I-C se concreta: la versión del normalizer implica las
  versiones de los catálogos que pueden cambiar su salida (`catalog_versions`, única declaración). El "contrato genérico
  `Normalizer` no cambia" de sus consecuencias queda superado: lo sustituye `CollectionNormalizer` (ADR-041). Qué
  normalización consume un Run (punto 7) sigue pendiente de ADR-042 (propuesta).

---

## Decisiones de infraestructura genérica compartida (SPEC-PIPE-001 y SPEC-PIPE-002)

Redactadas tras DECIDE (2026-09-30). **Estado:** ADR-040 y ADR-041 **ACEPTADAS** (DECIDE del usuario, 2026-10-04,
tras tres VERIFY de SPEC-PIPE-001, el último PASS WITH OBSERVATIONS); ADR-042 y ADR-043 **PROPUESTAS**. Recogen
decisiones tomadas por el usuario (OD-P1…OD-P7, OD-A1…OD-A6, N1…N5, N7). Ninguna está implementada: no cambian código,
modelos, schemas ni tests. Las enmiendas de ADR-040 y ADR-041 se han aplicado como notas en las ADR afectadas; las de
ADR-042 y ADR-043, no. Detalle: `specifications/PIPELINE_ACQUISITION_NORMALIZATION.md` (SPEC-PIPE-001) y
`specifications/ANALYSIS_ENTRY.md` (SPEC-PIPE-002). Se aceptan juntas porque se referencian entre sí.

### ADR-040 — Catálogos de fuentes y capabilities, `Collection.mode` y contrato de collector (1B.4)
- **Estado:** **ACEPTADA** (DECIDE del usuario, 2026-10-04, tras tres VERIFY de SPEC-PIPE-001; el último, PASS WITH
  OBSERVATIONS). **Implementación autorizada** (AUTHORIZE de SPEC-PIPE-001, 2026-10-04; capas L0–L5 con gates);
  todavía no implementada.
- **Problema:** no existen los catálogos de ADR-027; `Collection` no registra el modo de adquisición; el papel de
  `SourceType`, la selección de normalizer, la versión de los catálogos y las condiciones para interpretar una ausencia
  por modo están sin decidir; los campos diferidos `source_version` y `data_period` no tienen regla; la obligatoriedad
  de `import_metadata` no está fijada en el modelo.
- **Contexto:** ADR-027 (catálogos YAML; el papel de `SourceType` "se concreta al implementar el catálogo"); ADR-034 C-C
  e `IMMUTABLE_FIELDS` (identidad de la adquisición; huella = `source_id + capability_id + request`); ADR-035 K-1 ("la
  1B.4 generalizará este contrato sin romperlo"), K-4 y K-5; ADR-038 PD-5, PD-6 y A1 ("lo derivable no se declara";
  `Collection.status` = ingesta del artefacto, no completitud de la herramienta). [O] No hay Collections guardadas en
  ningún store: cambiar la huella no exige migración. [O] El vertical slice de la Fase 0 está en código de producción y,
  migrado tal cual, exigiría entradas de Search en los catálogos de producción.
- **Decisiones:**
  - **D-A1 — `SourceType` (OD-P1):** el enum se congela (no se amplía ni decide nada nuevo); el catálogo es la
    autoridad. Retirada posterior, fuera de este ADR. *Alternativas:* clave corta alineada con el catálogo (duplica la
    fuente de verdad y exige un valor por proveedor, lo que ADR-027 descarta); retirada inmediata (trabajo sin beneficio
    en la 1B.4).
  - **D-A2 — Catálogos (SPEC-PIPE-001 C1, C2):** `catalog/sources.yaml` y `catalog/capabilities.yaml`, estáticos, con
    tipos y cargador en `catalog` (patrón de `finding_codes.yaml`). El cargador recibe el **conjunto de catálogos** que
    debe usar (producción o prueba). **Contenido de producción: solo `native_crawler` y sus capabilities.**
    `CapabilityDescriptor.measurement_kind` conserva el diseño aceptado de COLLECTOR_ARCHITECTURE §3 (uno por
    capability) y se valida contra los 13 valores de §7 (enum `MeasurementKind`); si debe pasar a cada salida o
    propiedad queda **abierto** (PSI/CrUX). *Alternativa:* entidades persistidas (descartada en ADR-027).
  - **D-A3 — Versión de catálogo (N5):** cada fichero de catálogo declara `version` explícita. *Alternativa:* usar
    `code_version` (ambiguo con cambios sin commit).
  - **D-A4 — Selección de normalizer (N4):** `CapabilityDescriptor` declara, por modo, el `normalizer_id`; la versión es
    la del código y el Run la fija a través del `NormalizationOutcome`. El driver comprueba esa selección antes de
    normalizar (ADR-041 D-B8). En `import_export`, la capability referencia el catálogo de importación **solo por id**:
    declara qué contrato necesita; la versión exacta la declara el normalizer (ADR-041 D-B2). *Alternativa:* selección
    implícita en el driver o en el resolvedor (no reproducible si conviven versiones).
  - **D-A5 — `absence_semantics` por modo (C2):** la finalización de una Collection (estado terminal) **no** implica la
    completitud de la fuente. Por cada modo, `absence_semantics` declara si una ausencia de sujeto es interpretable y
    qué condiciones exige: en `crawl`, el estado exigido de la Collection; en `import_export`, además, las entradas de
    `import_metadata` que deben estar `known` (con el valor exigido, si aplica), porque `Collection.status` solo
    describe la ingesta (ADR-038 PD-6); en `pull_api`, las condiciones de la respuesta que declare la fuente; en
    `manual_entry`, ninguna salvo declaración expresa. Sin condiciones declaradas para un modo, ninguna ausencia de
    sujeto es interpretable en ese modo. La **estructura detallada** de las condiciones queda **abierta** hasta su
    primer consumidor (el vertical slice); mientras tanto, **el crawler nativo no declara condiciones** (valor seguro:
    ninguna ausencia de sujeto interpretable): sus modos no incluyen la clave `absence_semantics`. `absence_semantics`
    no declarada **no** equivale a ausencia interpretable del sujeto, sino a lo contrario. *Alternativa:*
    `absence_semantics` única por capability con "Collection `complete`" como condición (produce ausencias falsas en
    imports: contradice ADR-038 PD-6).
  - **D-A6 — `Collection.mode` inmutable (OD-P2a):** obligatorio (`pull_api` | `import_export` | `crawl` |
    `manual_entry`) y en `IMMUTABLE_FIELDS`. Debe pertenecer a `modes[]` de su capability: lo comprueba quien crea la
    Collection (collector, `AcquisitionRunner` o tarea genérica de importación) antes de guardar la revisión 1, porque
    el modelo no puede consultar el catálogo (principio de ADR-020); un modo no admitido → la Collection no se crea
    (RC-11). *Alternativa:* revisable (una Collection podría reinterpretarse con otro normalizer; rompe la
    trazabilidad).
  - **D-A7 — `mode` en la huella (OD-P2b):** `request_fingerprint` = sha256 del JSON canónico de
    `source_id + capability_id + mode + request`. *Alternativa:* fuera de la huella, confiando en que cada `request` ya
    distinga los modos (garantía implícita que depende del diseño de cada fuente).
  - **D-A8 — `import_metadata` (C12):** obligatorio **si y solo si** `mode = import_export` (ADR-038 PD-5); estructura
    de ADR-038 A1; inmutable: entra en `IMMUTABLE_FIELDS`. *Alternativa:* opcional en `import_export` (contradice PD-5:
    la información para interpretar el dataset no se omite en silencio).
  - **D-A9 — `source_version` (OD-P6a):** no hay campo genérico. Ubicación por modo: `import_export` → entrada de
    `import_metadata`; `pull_api` → `request`; `crawl` → `producer_version` del paso de provenance de cada raw.
    *Alternativa:* campo genérico en `Collection` (redundante en los tres modos).
  - **D-A10 — `data_period` (OD-P6b):** no hay campo; el periodo se deriva y viaja en los objetos y la provenance. Si
    una fuente no permitiera derivarlo, añadirlo es aditivo. *Alternativa:* campo declarado (dos fuentes de verdad). Los
    demás diferidos de ADR-034 C-D (`data_as_of`, `client_version`, `credential_alias`, `cost`, `duplicate_of`) siguen
    diferidos.
  - **D-A11 — Contrato de collector (SPEC-PIPE-001 C5):** generalización aditiva de ADR-035 K-1: cada collector declara
    `source_id`, capabilities y `mode`, que deben existir en los catálogos; tarea genérica de importación de ficheros
    que ingiere sin interpretar.
  - **D-A12 — Sin semántica de Search en el núcleo (decisión 7, alternativa C):** el slice de la Fase 0 pasa a ser un
    dominio de prueba con catálogos de prueba cargados solo por los tests (fuente con el slug `fixture`, compatible con
    la validación de `Source.id`; capabilities, catálogos y propiedades con prefijo `fixture.`); ninguna fuente,
    capability ni propiedad `search.*` en los catálogos de producción. `SearchPerformance` se conserva en `models` para
    el futuro dominio GSC. *Alternativas:* catálogo `search.*` provisional en producción (semántica de GSC antes de la
    fuente real y retrabajo probable); mantener el slice con el contrato antiguo (dos contratos vivos, contra OD-A4 y
    OD-P5).
- **Consecuencias:** modelos `Collection` (`mode`, `import_metadata`) y su schema; `compute_request_fingerprint` y
  `IMMUTABLE_FIELDS` (con `mode` e `import_metadata`); enum `MeasurementKind` (13 valores de §7); comprobación de `mode`
  ∈ `modes[]` al crear la Collection; tests que construyen `Collection` y el crawler nativo (`mode = crawl`); catálogos
  YAML, tipos y cargador con conjunto inyectable; `NativeCrawler` declara sus capabilities por catálogo; catálogos de
  prueba `fixture.*` en `tests/`.
- **Invariantes:** P-8 (añadir una fuente = entradas de catálogo; `SourceType` no se amplía); P-10 (sin semántica de una
  fuente concreta; sin `search.*` en producción); P-15 (`mode` inmutable, en la huella y en `modes[]` de su capability;
  `import_metadata` si y solo si `import_export`, inmutable); P-17 (finalización de Collection ≠ completitud de la
  fuente); ningún normalizer se elige de forma implícita; ningún dato de cliente en catálogos (P-9).
- **ADRs que modifica o enmienda (aplicado el 2026-10-04 como notas en esas ADR):** implementa ADR-027 y concreta su consecuencia sobre `SourceType`;
  **enmienda ADR-034 C-C** (fórmula de la huella) y la lista de identidad inmutable; generaliza ADR-035 K-1 de forma
  aditiva (`protocols.Collector` conserva `source_type`); aplica ADR-038 PD-5, PD-6 y A1 a `import_metadata`,
  `absence_semantics`, `source_version` y `data_period`; cierra los diferidos `mode`, `import_metadata`,
  `source_version` y `data_period` de ADR-034 C-D.
- **Estado de las decisiones:** todas cerradas por el usuario (DECIDE, 2026-09-30; RC-11 tras el primer VERIFY).
  Abiertas y fuera de este ADR: retirada de `SourceType`; estructura detallada y contenido de `absence_semantics`;
  `measurement_kind` por capability o por salida/propiedad.

### ADR-041 — Contrato de normalización por Collection (implementa ADR-039)
- **Estado:** **ACEPTADA** (DECIDE del usuario, 2026-10-04, tras tres VERIFY de SPEC-PIPE-001; el último, PASS WITH
  OBSERVATIONS). **Implementación autorizada** (AUTHORIZE de SPEC-PIPE-001, 2026-10-04; capas L0–L5 con gates);
  todavía no implementada.
- **Problema:** la normalización es por raw (`protocols.Normalizer`) o por una frontera propia del crawl sin registro;
  un defecto de una sola unidad aborta toda la Collection ([O] el crawler escribe el cuerpo antes que el sobre, así que
  un crawl interrumpido no se puede normalizar); falta concretar el contenido del `NormalizationOutcome` de ADR-039,
  cuándo se puede normalizar, cómo se relaciona su identidad con las versiones de catálogo, cómo se registra
  `mapping_unverified` y qué contrato de lectura necesitan sus consumidores.
- **Contexto:** ADR-039 (registro `normalized` | `rejected`, escrito el último; I-C: el resultado depende también de la
  versión del catálogo; tabla de mapeo por columna; fuera de alcance los estados en curso o fallidos; enmienda de D-1e:
  `Unavailability` es la taxonomía de no autoridad); ADR-036 D-1d, D-1e, D-1j, I-5, I-12, I-13, A2.3; ADR-037
  (`put_idempotent`); ADR-034 (estados terminales definitivos; raws solo en `acquiring`); ADR-035 K-3 (un estado HTTP es
  un dato); ADR-038 A1; ADR-032 (JSONL). [O] La docstring de `Unavailability` en `models/enums.py` sigue describiendo la
  versión anterior a ADR-039.
- **Decisiones:**
  - **D-B1 — Definición:** normalizar una Collection es una función determinista y total de (normalizer y versión,
    versiones de catálogo declaradas por el normalizer, raws sellados de una Collection terminal, `import_metadata`) a
    (objetos, un registro). La unidad de interpretación la declara cada normalizer.
  - **D-B2 — Versiones de catálogo (C1, RC-3, RC-4):** cada normalizer declara las versiones exactas de los catálogos
    **cuya modificación puede cambiar directamente su salida** (p. ej. el catálogo de importación de su fuente, que la
    capability referencia solo por id: **la capability declara qué contrato necesita; el normalizer declara qué versión
    exacta sabe interpretar**; RQ-3); **su versión implica esas versiones** (cambiar uno de esos catálogos exige versión
    nueva del normalizer). **No** incluye el catálogo global de capabilities cuando este solo selecciona el normalizer o
    aporta información al análisis. La **tabla de mapeo no es un catálogo**: va versionada con el normalizer (ADR-039).
    Un normalizer sin catálogos de salida (el crawler nativo) declara `catalog_versions` vacío. El driver compara esas
    versiones con las de los catálogos cargados que recibe; una discrepancia es un **fallo del sistema** (sin registro
    ni objetos). Las versiones usadas se registran en el `TransformationStep` del registro. Así el id (Collection,
    normalizer, versión) es coherente con ADR-039 I-C. *Alternativas:* incluir las versiones de catálogo en el id del
    registro (varios registros "vigentes" por normalizer y versión, y ambigüedad para el Run); declarar la versión
    también en la capability (dos fuentes de verdad para la misma versión; RQ-3); no comprobar (mismo id con resultado
    distinto → `IdempotencyConflictError` o un Run que fija algo ambiguo); incluir el catálogo de capabilities (toda
    edición del fichero obligaría a versionar y renormalizar todos los normalizers); catálogo de mapeo independiente
    (contradice ADR-039, que versiona la tabla con el normalizer).
  - **D-B3 — Clases de fallo (N1):** *marco* (no se sabe qué son las unidades) → `rejected`; *unidad* (una unidad
    defectuosa) → descarte contado y se sigue; *sistema* (integridad de storage, E/S, versiones de catálogo, normalizer
    que no acepta la Collection o que el catálogo no selecciona, bug) → excepción sin registro ni objetos. Un defecto de
    lo que envió la fuente es un **dato**, nunca un descarte. *Alternativas:* todo o nada (un crawl interrumpido queda
    inutilizable); tercer estado `partial` (un segundo significado de "partial" junto a `CollectionStatus`, contra
    ADR-039 I-A, y tres casos para todo consumidor).
  - **D-B4 — Descartes:** `outcome` sigue siendo `normalized` | `rejected`. `normalized` lleva `discarded_units:
    dict[DiscardReason, int]`, con `DiscardReason` cerrado: `unit_incomplete` (falta una parte), **`unit_ambiguous`**
    (las partes no se pueden emparejar de forma única: varios candidatos; no falta nada, sobra; C11), `unit_malformed`,
    `unit_invalid`, `unit_unsupported`. Sin umbral en el normalizer; si se descartan todas las unidades, sigue siendo
    `normalized` con cero objetos. La lista de unidades descartadas (raws, localizador, motivo; sin valores) va en un
    índice interno. *Alternativas:* lista completa en el modelo (sin cota); solo excepción; `unit_incomplete` para la
    ambigüedad (semánticamente falso).
  - **D-B5 — Contenido del registro (OD-P4):** además de lo fijado en ADR-039: `objects_digest` (sha256 de los ids
    ordenados de los objetos), `inputs_digest` (sha256 de los `raw_hash` ordenados de todos los raws cubiertos),
    `discarded_units` y `unverified_fields`. Sin lista de ids de objetos. *Alternativas:* solo recuentos (no detecta un
    objeto perdido o sustituido); lista completa de ids (no escala en un crawl).
  - **D-B6 — `mapping_unverified` y no autoridad (C6, OD-A3 en su parte de normalización):**
    - **una entrada en `unavailable` significa no autoritativo, no necesariamente ausente.** Todo consumidor distingue
      el nivel: solo `not_supported` y `not_available` son ausencia del dato; `mapping_unverified` no lo es;
    - `mapping_unverified` es un **estado del mapeo** (capa de mapeo, versionada con el normalizer) cuya consecuencia en
      NORMALIZED es la no autoridad del campo; **no** es `DataAvailability`, ni motivo de `not_available`, ni aviso;
    - tabla de mapeo en dos niveles, versionada con el normalizer y solo para normalizers que mapean columnas externas:
      columna de origen → campo canónico (`mapped` | `unverified`; una columna sin entrada es solo RAW) y campo canónico
      (`mapped` | `unverified` | `not_supported`);
    - un campo `mapping_unverified` tiene valor vacío (`None` o `[]`): lo valida el **modelo propietario** (como hoy
      `_check_unavailable` para los otros dos niveles), no `FieldUnavailability`, que no conoce el valor;
    - como la tabla es por esquema y versión, el estado es uniforme en una normalización y se registra una vez en
      `NormalizationOutcome.unverified_fields` (nombres de campo, nunca valores);
    - se **conservan** los nombres `Unavailability`, `unavailable` y `FieldUnavailability.availability`; la docstring de
      `Unavailability` se corregirá al implementar para decir "motivo de no autoridad de un campo normalizado; no es
      `DataAvailability`".
    *Alternativas:* campo paralelo `unverified` (descartado en ADR-039: dos comprobaciones de autoridad); renombrar a
    `non_authoritative`/`FieldAuthority` (limpieza sin cambio semántico que amplía el alcance a modelos implementados en
    ADR-036; se descarta por ahora).
  - **D-B7 — Precondición (OD-P3):** se normaliza cualquier estado terminal salvo `not_attempted`, también con cero
    raws; nunca `requested` ni `acquiring`. Un import `failed` sin ficheros produce `normalized` con cero objetos, no
    `rejected`. Pedir la normalización de una Collection que no cumple la precondición es un **fallo del sistema**:
    excepción antes de cualquier persistencia, sin registro ni objetos. *Alternativas:* solo `complete` y `partial`
    (mezcla calidad con interpretabilidad); incluir `acquiring` (raws no sellados; registro no determinista).
  - **D-B8 — Contrato y driver (OD-P5, RC-2, RQ-2, RQ-4):** `protocols.CollectionNormalizer` puro (`id`, `version`,
    `catalog_versions`, `accepts`, `normalize(collection, raws: protocols.RawReader) -> NormalizationResult`).
    `RawReader`, hoy definido en `normalizers/http_exchange.py`, se mueve a `protocols` sin cambiar sus métodos. El
    `NormalizationDriver` genérico vive en `normalizers` y es el único que escribe. Recibe el `NormalizationStore`, los
    catálogos cargados (`catalog.CatalogSet`), el `collection_id` de la Collection a normalizar y el normalizer, y antes
    de normalizar: lee la Collection con `get_collection(collection_id)`; comprueba la precondición (D-B7); comprueba
    que `normalizer.accepts` coincide con (`source_id`, `capability_id`, `mode`) de la Collection y que el
    `normalizer_id` del catálogo para capability × modo es el del normalizer; y compara `catalog_versions` con los
    catálogos cargados. Cualquier fallo en esas comprobaciones es un fallo del sistema: excepción, sin
    `NormalizationOutcome` y sin objetos persistidos. Después escribe en este orden: **objetos con `put_idempotent`**,
    **índices con `put_normalization_index`** y, el último, **`NormalizationOutcome` con `put_idempotent`**. Se
    **retira** `protocols.Normalizer`. *Alternativas:* conservar el protocolo por raw como contrato público (permite
    normalizar sin registro, contra ADR-039 I-H); confiar la selección solo a quien llama al driver (un normalizer
    equivocado produciría un registro "válido"); validarla en el modelo `Collection` (no puede consultar catálogos).
  - **D-B9 — Contratos de lectura y escritura (OD-P7, C10, RC-1):** `protocols.NormalizationReader` (`get_outcome`,
    `outcomes_of`, `objects_of`, `discarded_units_of`) y `protocols.NormalizationStore` para el driver (`RawReader` +
    `NormalizationReader` + `get_collection(collection_id)` + `put_idempotent` +
    `put_normalization_index(outcome_id, object_ids, discarded)`, idempotente), contrato **mínimo** de
    adquisición/normalización (no un `Repository` genérico), que sustituye al actual `CrawlNormalizationStore`.
    `NormalizationReader` se incluye por decisión de RQ-1 (lectura de los propios resultados con el mismo contrato);
    ningún paso del driver lo exige ni cambia por ello;
    `protocols.Repository` no cambia. Ni el driver ni el
    resolvedor de `runs` importan `storage` ni `FilesystemRepository`. La implementación mantiene índices internos por
    registro (objetos y descartes), verificados con los digests. *Alternativas:* recorrer el JSONL por provenance (sin
    verificación de integridad); que `runs` use `FilesystemRepository` directamente (acopla una capa a un backend).
  - **D-B10 — Crawler nativo:** tabla de SPEC-PIPE-001 C10. La regla de emparejamiento de ADR-036 I-13 no cambia; su
    consecuencia pasa de "error de integridad" a descarte de la unidad (`unit_incomplete` o `unit_ambiguous`). Un raw de
    otra fuente en la Collection es un fallo del sistema.
  - **D-B11 — Dominio de prueba (decisión 7):** `GscCsvNormalizer` y el CSV sintético pasan a `tests/` como dominio de
    prueba (fuente `fixture`; capabilities y catálogos `fixture.`); recorren la importación genérica, el driver, el
    descarte (`unit_invalid`) y el rechazo (columnas ausentes → `rejected`). Hasta SPEC-PIPE-002 M3, la prueba de
    extremo a extremo combina esta normalización con el analyzer, la regla y el informe actuales y debe seguir en verde.
    Los tests de contrato de COLLECTOR_ARCHITECTURE §12 aplicables se enumeran en SPEC-PIPE-001 §9 (T-06, T-08 y
    T-10…T-12 excluidos, con motivo).
- **Consecuencias:** modelo `NormalizationOutcome` y enum `DiscardReason`; `protocols` cambia (se retira `Normalizer`,
  entran `CollectionNormalizer`, `RawReader`, `NormalizationReader` y `NormalizationStore`); comprobación de valor vacío
  de `mapping_unverified` en los modelos propietarios; driver genérico con lectura de la Collection y comprobaciones de
  selección y de versiones de catálogo;
  `HttpExchangeNormalizer` migra; `GscCsvNormalizer` pasa al dominio de prueba; los cuatro tests que hoy esperan
  `ExchangeIntegrityError` pasan a comprobar el descarte (cobertura igual o mayor); índices internos del storage;
  docstring de `Unavailability`.
- **Invariantes:** P-4, P-5, P-6, P-7 (`unavailable` = no autoritativo), P-11 (`rejected` solo por el marco), P-12
  (defecto de la fuente = dato), P-13 (fallo del sistema sin registro), P-14 (solo Collections terminales salvo
  `not_attempted`), P-16 (con descartes no se concluye ausencia de sujeto), P-18 (la versión del normalizer implica sus
  versiones de los catálogos que pueden cambiar su salida; única declaración de esas versiones), P-19 (solo el
  normalizer que acepta la Collection y que el catálogo selecciona). Se mantienen ADR-039 I-A…I-H.
- **ADRs que modifica o enmienda (aplicado el 2026-10-04 como notas en esas ADR):** implementa ADR-039 y ADR-038 A1 (reparto estructural/catálogo);
  **amplía ADR-039** (digests, `discarded_units`, `unverified_fields`; el conjunto `normalized` | `rejected` no cambia;
  la tabla por columna se precisa en dos niveles sin cambiar su decisión); **sustituye ADR-036 D-1d** (previsto en la
  propia D-1d); **enmienda ADR-036 I-13** (consecuencia: descarte de la unidad), aceptado por el usuario en DECIDE.
- **Estado de las decisiones:** todas cerradas por el usuario (DECIDE, 2026-09-30). Tras el segundo VERIFY se añadieron,
  sin decisiones nuevas de arquitectura: **RQ-1** (contrato completo del store del driver) → D-B9 y criterio 14 de
  SPEC-PIPE-001; **RQ-2** (el driver comprueba `accepts` y el `normalizer_id` del catálogo) → D-B3, D-B8, invariante
  P-19, SPEC-PIPE-001 C6 paso 3 y criterio 15; **RQ-3** (la versión del catálogo de importación solo se declara en
  `catalog_versions`; la capability lo referencia por id) → D-B2, P-18, SPEC-PIPE-001 C2, C6 paso 4 y criterios 1 y 15,
  y ADR-040 D-A4; **RQ-4** (orden de escritura) → D-B8. Abierto y fuera de este ADR: desempate determinista de cuerpos
  idénticos en I-13.

### ADR-042 — Entradas del Run y ejecutor determinista (cierra OI-003)
- **Estado:** PROPUESTA (PROPOSED). No aceptada. Implementación NO autorizada.
- **Problema:** el Run no registra qué consume ni guarda los parámetros que usa; no existe un ejecutor del Run (el slice
  de la Fase 0 lo orquesta un test); el ensamblador no comprueba el estado del Run.
- **Contexto:** ADR-025 (el Run consume 1..N Collections; "`Run` gana `consumed_collection_ids`"); ADR-026 (provenance de
  análisis); ADR-019 (revisiones); ADR-020 (validaciones que requieren resolución en el ensamblador); ADR-039 punto 7
  (qué normalización consume un Run se decide al diseñar el consumo); ADR-010 y `.importlinter` (`pipeline-layers`,
  `nobody-imports-agents`); `workflows/README.md` ("deterministas antes que agentic"); [O] `Diagnosis` no admite
  `confidence_method = deterministic`; [O] `Run` tiene hoy `period`, `comparison_period` y `tool_versions`;
  [O] `WorkflowState` es mutable y vive en `runs/<run_id>/state.json` (ADR-022).
- **Decisiones:**
  - **D-C1 — `RunPlan` (OD-A1):** value object inmutable con periodos, entradas fijadas (`NormalizationOutcome` +
    `objects_digest`), analyzers y reglas con versión, **parámetros completos** de cada regla y versiones de los
    catálogos. El Run se crea con su plan, que no cambia entre revisiones. `consumed_collection_ids` es derivado.
    *Alternativas:* fijar Collections (no identifica la normalización ni su versión); fijar solo outcomes (faltan
    catálogos, analyzers y parámetros); solo `config_snapshot_hash` (no permite recuperar los umbrales).
  - **D-C2 — Una sola fuente de verdad (C7):** `period` y `comparison_period` viven solo en el plan (salen del nivel
    superior del Run); las versiones de analyzers y reglas viven solo en el plan y `tool_versions` queda para
    dependencias externas; los parámetros de las reglas viven solo en el plan (`config_snapshot_hash` identifica la
    configuración completa, no la sustituye); `project_id` vive solo en el Run. *Alternativa:* duplicar en Run y plan
    (dos fuentes de verdad que pueden divergir).
  - **D-C3 — Resolución (OD-A6a):** el resolvedor verifica existencia y `objects_digest`; una entrada `rejected` es una
    limitación. Lee solo por `NormalizationReader` y `Repository` (ADR-041 D-B9). `AnalysisInput` (transitorio) vive en
    `protocols`. *Alternativa:* el tipo en el paquete que lo construye (los analyzers dependerían de su constructor).
  - **D-C4 — Capa `runs` (OD-A6b, N3):** paquete `agentic_seo.runs` en `pipeline-layers` entre `rules` e
    `interpreters` (`reports > interpreters > runs > rules > analyzers > normalizers > collectors`), incluido en los
    contratos sin LLM y sin SDK de Google, y como origen en `nobody-imports-agents`. No importa `storage`.
    *Alternativas:* dentro de `analyzers` (no puede llamar a las reglas); en `workflows` (sin garantías de capa ni de
    "sin LLM", y mezcla el núcleo de reproducibilidad con la orquestación de procesos); por encima de `reports` (podría
    importar `interpreters`).
  - **D-C5 — Ejecutor:** `execute(project_id, plan, reader, repo, catalogs, analyzers, rules, clock) -> RunResult`.
    Antes de crear el Run verifica que analyzers, reglas **y versiones de los catálogos cargados** coinciden con el plan
    (C8); si no, no crea el Run. Después resuelve, ejecuta analyzers y reglas en orden de id, valida la salida contra el
    catálogo de propiedades, comprueba EV-1…EV-3 (ADR-043), persiste con `put_idempotent` y cierra el Run como última
    escritura. Ejecuta un plan; **no decide qué ejecutar**. Diagnóstico, composición del informe y `WorkflowState`
    quedan fuera.
  - **D-C6 — Claves deterministas (C9):** ids deterministas a partir de `run_id` y la clave natural: `Observation`
    (`producer_id`, `producer_version`, `subject`, `property`, `dimensions`); `Finding` (`rule_id`, `rule_version`,
    `finding_code`, sujetos afectados ordenados); `Evidence` (`rule_id`, `rule_version`, `observation_id`, `locator`).
    *Alternativas:* ids aleatorios (sin idempotencia ni comparación entre ejecuciones); clave de `Finding` sin la regla
    (dos reglas con el mismo código colisionarían).
  - **D-C7 — Fallo:** cualquier excepción deja el Run `failed`; sus objetos quedan (append-only) pero ningún informe los
    acepta; un Run `failed` no se reanuda (se crea otro).
  - **D-C8 — Limitaciones de cierre:** la revisión de cierre del Run lleva `limitations: list[str]` (entradas
    rechazadas, descartes, campos `mapping_unverified`, Collections `partial`/`failed`, campos no autoritativos). Su
    forma estructurada sigue abierta.
  - **D-C9 — Ensamblador (ADR-020):** nuevas comprobaciones: todo objeto de análisis del informe pertenece a un Run
    `completed`; los `NormalizationOutcome` fijados por cada Run del informe existen; EV-1…EV-2 (ADR-043).
- **Consecuencias:** `Run` gana el plan y las limitaciones de cierre y pierde `period`/`comparison_period` de nivel
  superior, con comprobación de revisión; paquete `runs`; `.importlinter` (capa nueva y listas de contratos); test de
  arquitectura con módulo de prueba (patrón de ADR-024); `ReportAssembler`; el dominio de prueba pasa por el ejecutor.
  `WorkflowState` no cambia (revisión abierta).
- **Invariantes:** A-1, A-2, A-5; E-1 (`runs` no importa `interpreters`, `reports`, `workflows`, `agents`, `storage` ni
  LLM); E-2 (plan fijado, inmutable y con una sola fuente de verdad por dato); E-3 (cierre `completed` el último;
  informes solo con Runs `completed`); E-4 (el ejecutor no decide qué se ejecuta); E-5 (un Run `failed` no se reanuda);
  E-6 (versiones de catálogo cargadas = las del plan).
- **ADRs que modifica o enmienda (al aceptarse):** implementa ADR-025 y ADR-026 y **cierra OI-003**; **precisa
  ADR-025** (`consumed_collection_ids` derivado, no almacenado); cambia el modelo `Run` de la Fase 0 (ADR-019 no
  cambia); **amplía ADR-020** (tres comprobaciones nuevas); **cambia `pipeline-layers`** (ADR-010; el número de
  contratos no cambia); resuelve el punto 7 de ADR-039.
- **Estado de las decisiones:** todas cerradas por el usuario (DECIDE, 2026-09-30). Abiertas y fuera de este ADR:
  limitaciones estructuradas; revisión de `WorkflowState`.

### ADR-043 — `Observation`, `DataAvailability`, contratos de `Analyzer` y `Rule`, y separación de dominios
- **Estado:** PROPUESTA (PROPOSED). No aceptada. Implementación NO autorizada.
- **Problema:** `Metric.value: float` no representa datos categóricos ni disponibilidad; `Rule` solo recibe `Metric` y no
  tiene contexto, así que no puede aplicar las reglas de ausencia; `Observation`, `DataAvailability` y
  `measurement_kind` están aprobadas pero sin mecanismo; nada impide mezclar la lógica de dominios distintos; no está
  definida la atribución de fuente de la evidencia cuando una observación puede tener varias fuentes.
- **Contexto:** ADR-029 (`Observation` general; `Metric` se conserva como concepto; mecanismo "especialización, vista
  tipada o catálogo de métricas", sin eliminación ciega; objetivo de compatibilidad "no romper `Metric`");
  ADR-028 y COLLECTOR_ARCHITECTURE §6.3 (disponibilidad; `no_data` = "se preguntó con éxito y la fuente no devolvió fila
  para este sujeto"); COLLECTOR_ARCHITECTURE §7 (13 valores de `measurement_kind`; comparar tipos exige declararlo);
  ADR-018 (`Metric` entidad con provenance); ADR-017 (`Rule` → `RuleResult`, `params_model`); ADR-014 (naturaleza y
  origen de la evidencia; `EvidenceNature.DERIVED`); ADR-036 I-9 (`LinkEdge` solo en el Run); ADR-038 PD-6; ADR-039 I-D;
  COLLECTOR_ARCHITECTURE §8.3; separación GSC/GEO decidida por el usuario. [O] No hay métricas guardadas en ningún
  store; `measurement_kind` no existe en código; `Evidence.source_id` es singular y `Provenance.source_ids` es lista.
- **Decisiones:**
  - **D-D1 — `Observation` única entidad de medición (OD-A2):** campos de SPEC-PIPE-002 A4, `run_id` obligatorio, id
    determinista a partir de `run_id` y la clave natural (ADR-042 D-C6). **`Metric` deja de ser entidad persistida:** el
    catálogo de propiedades declara las propiedades de tipo métrica y `Metric` es una vista tipada no persistida.
    *Alternativas:* (A) entidades independientes (las métricas no tendrían disponibilidad: falla con GSC `no_data` y con
    `insufficient_data`; dos caminos de evidencia); (B) `Metric` como subclase (polimorfismo en el storage por clase y
    resolución ambigua de `observation_id`); ampliar `Metric` con `JsonValue` (llamar métrica a "title ausente" es falso;
    ADR-029 ya eligió el nombre).
  - **D-D2 — `measurement_kind` (C14):** enum cerrado con **exactamente** los 13 valores de COLLECTOR_ARCHITECTURE §7;
    sin valores nuevos. Clasifica cómo se midió el dato de origen. **La derivación no es un `measurement_kind`:** la
    representan el `TransformationStep` del analyzer y `EvidenceNature.DERIVED`. Una observación hereda el
    `measurement_kind` de las capabilities de sus entradas; si sus entradas necesarias tienen `measurement_kind`
    distintos y no hay justificación explícita, la ejecución falla (hoy no existe mecanismo de justificación: toda
    mezcla falla). *Alternativas:* valor `derived` (mezcla dos ejes que ADR-014 separa); `measurement_kind` libre por
    analyzer (permitiría comparar campo con laboratorio sin declararlo, contra §7).
  - **D-D3 — Contrato del `Analyzer` (OD-A4):** `analyze(inputs: Sequence[AnalysisInput], run) -> AnalyzerResult(
    observations, limitations)`, con `produces`. Sustituye al contrato actual en una capa. Sin encadenamiento en la v1.
    *Alternativa:* convivencia temporal (dos contratos públicos).
  - **D-D4 — `DataAvailability` y ausencias (C2, C3):** se implementa el enum de ADR-028.
    - **Ausencia de campo** (en un objeto autoritativo): es un valor; se expresa como `observed` con valor vacío del
      dominio de la propiedad o `zero_value` en recuentos; **nunca** `no_data` ni `value = None`; no exige completitud de
      la Collection.
    - **Ausencia de sujeto:** `no_data` queda reservado para ella. Un finding exige `zero_value` de la fuente, o
      `no_data` + las condiciones de `absence_semantics` **del modo** de la Collection (ADR-040 D-A5; en
      `import_export`, las entradas de `import_metadata` exigidas) + registro `normalized` sin descartes.
    - **O-5:** nunca se infiere ausencia de que falte una observación.
    *Alternativas:* `no_data` para campos vacíos (bloquearía findings de campo válidos en crawls `partial` y contradice
    la definición de ADR-028); "Collection `complete`" como condición universal (ausencias falsas en imports, contra
    ADR-038 PD-6).
  - **D-D5 — `mapping_unverified` en el análisis (cierra OD-A3):** un campo `mapping_unverified` no produce observación;
    produce una limitación por (registro, campo) y aparece en `RuleContext`; no es un valor de `DataAvailability` (no se
    enmienda ADR-028). Por O-5, la falta de esa observación no permite conclusiones. *Alternativas:* observación
    `not_available` (afirma algo falso: el dato existe); nuevo valor `unverified` en `DataAvailability` (información por
    sujeto redundante, porque el estado es uniforme por normalización, y enmienda ADR-028 sin necesidad).
  - **D-D6 — Contrato de `Rule` (N2):** `evaluate(input: RuleInput, params, run) -> RuleResult`; la regla declara
    `consumes`; `RuleInput` = observaciones consumidas + `RuleContext` de solo lectura (estado, modo, `absence_semantics`
    del modo, entradas de `import_metadata` exigidas, cobertura, resultado de normalización con descartes y
    `unverified_fields`). Las reglas no acceden al storage y registran en su paso de provenance los hechos de contexto
    usados. `RuleResult` y `params_model` no cambian. *Alternativas:* mantener `Sequence[Metric]` (sin datos
    categóricos ni contexto); pasar el storage a la regla (rompe la pureza y la reproducibilidad).
  - **D-D7 — Referencias:** `Evidence.metric_id` → `observation_id`; `Finding.metric_ids` → `observation_ids`;
    `Diagnosis.affected_metric_ids` → `affected_observation_ids`; `AuditReport.metric_ids` → `observation_ids` (solo las
    observaciones citadas). Las referencias por nombre de métrica (`ValidationPlan.metric`,
    `Recommendation.target_metric`, `Experiment.dependent_metrics`) pasan a ser ids de propiedad.
  - **D-D8 — Fuente única de la evidencia (provisional):** `Evidence.source_id` se mantiene **singular**. Para evidencia
    del pipeline que cita una observación: **EV-1** la observación tiene exactamente una fuente en
    `provenance.source_ids`; **EV-2** `Evidence.source_id` es esa fuente y `Evidence.provenance.source_ids` = [esa
    fuente]; **EV-3** si no se cumple, el pipeline falla explícitamente (el ejecutor antes de persistir; el
    `ReportAssembler` al resolver, ADR-020); **EV-4** una observación puede tener varias fuentes, pero no puede ser citada
    por evidencia mientras rija EV-1. La evidencia con varias fuentes queda **abierta** para la especificación de análisis
    entre fuentes; la evolución no pierde información porque toda evidencia guardada bajo EV-1 tiene una sola fuente.
    *Alternativas:* convertir ya `source_id` en lista (complejidad sin consumidor en el vertical slice); elegir una
    fuente en silencio (atribución falsa).
  - **D-D9 — Catálogo de propiedades (OD-A5) y decisión 7:** por dominio, ids con prefijo, `version` explícita, cargador
    común con conjunto inyectable. El formato queda **abierto** hasta el vertical slice. **No hay catálogo de propiedades
    de producción** en este ADR; el dominio de prueba usa un catálogo `fixture.*` cargado solo por los tests.
    `SearchCtrAnalyzer` y `CtrOpportunityRule` migran como dominio de prueba. **Código de finding:**
    `SEARCH.CTR_BELOW_EXPECTED` sale de `catalog/finding_codes.yaml` y pasa a un fichero de fixture en `tests/` como
    `FIXTURE.CTR_BELOW_EXPECTED`, leído por la regla de prueba con el tipo `FindingCode` existente; sin cambios en el
    cargador de producción ni en el `ReportAssembler` (los códigos los valida la regla que los emite). Se hace a la vez que
    la regla sale de `src` (SPEC-PIPE-002 M3). *Alternativas:* catálogo `search.*` provisional en producción (semántica
    de GSC antes de la fuente real); marcar el código `implemented: false` y conservarlo en producción (deja semántica de
    Search en el catálogo del núcleo y, hasta M3, sería falso porque la regla aún existe); cargador de findings
    inyectable (arquitectura que hoy no se necesita).
  - **D-D10 — Separación de dominios (N7):** subpaquetes por dominio en `analyzers` y `rules` y contrato `independence`
    de import-linter, activo cuando existan dos dominios de producción con código; el dominio de prueba no cuenta.
- **Consecuencias:** modelos `Observation`, `DataAvailability` y `MeasurementKind`; se eliminan la entidad `Metric` y su
  schema; cambian `Evidence`, `Finding`, `Diagnosis`, `AuditReport` y sus schemas; `protocols` (`Analyzer`, `Rule`,
  `RuleInput`, `RuleContext`); `SearchCtrAnalyzer` y `CtrOpportunityRule` pasan al dominio de prueba;
  `SEARCH.CTR_BELOW_EXPECTED` sale del catálogo de findings de producción (fixture `FIXTURE.CTR_BELOW_EXPECTED` en
  `tests/`); el `ReportAssembler` resuelve observaciones y comprueba EV-1…EV-2.
- **Invariantes:** O-1…O-7, R-1, R-2, D-1, A-3, A-4, A-7, EV-1…EV-4 (SPEC-PIPE-002 §5).
- **ADRs que modifica o enmienda (al aceptarse):** implementa ADR-028 y ADR-029; **enmienda la nota de compatibilidad de
  ADR-029** (el mecanismo elegido es catálogo + vista tipada; `Metric` se conserva como concepto, no como entidad),
  aceptado por el usuario en DECIDE; **enmienda ADR-018** en lo que respecta a `Metric`; **enmienda ADR-017** (firma de
  `Rule.evaluate`); **enmienda el texto de ADR-036** sobre las salidas persistentes de `LinkEdge` (`Observation`,
  `Evidence`, `Finding`); **precisa la regla 1 de COLLECTOR_ARCHITECTURE §6.3** (condiciones por modo y cero descartes;
  `no_data` solo para sujetos); aplica COLLECTOR_ARCHITECTURE §7 sin ampliarlo.
- **Estado de las decisiones:** todas cerradas por el usuario (DECIDE, 2026-09-30). Abiertas y fuera de este ADR:
  formato del catálogo de propiedades; mecanismo de justificación para mezclar `measurement_kind`; encadenamiento de
  analyzers; evidencia con varias fuentes; naturaleza de `AIVisibilityObservation`.

### Decisiones sin cambio estructural
- **H-8 — `ProducerType`:** **confirmación**, no cambio. Se mantiene el modelo existente y sus restricciones: `REPORTER` puede producir `AuditReport` pero no `Evidence` (ADR-023).

### Principio de acceso a servicios externos (Fase 1A)
Las credenciales de DataForSEO, JetOctopus, Uberall y Google Business Profile, y la licencia
de pago de Screaming Frog, **no son requisito actual**. Todo collector o adapter se diseña
para **fixture/mock + API real**: primero se valida con fixtures sintéticos, exports
disponibles o datos de prueba, y las credenciales reales llegan después mediante integration
tests. Ver `COLLECTOR_ARCHITECTURE.md` §2.

---

## Asuntos abiertos

| ID | Estado | Resolución |
|---|---|---|
| OI-001 | **Cerrado** | ADR-023 |
| OI-002 | **Cerrado** | ADR-024 |
| OI-003 | **Diseño cerrado, implementación parcial** | ADR-026 (alternativa A); provenance de adquisición implementada (ADR-033, ADR-034); falta `Run.consumed_collection_ids` |

### OI-003 — `Provenance.run_id` es singular
Historia: abierto en la Fase 0; analizado en la Fase 1A (`PHASE1A_REVIEW.md` §9); **alternativa
A aprobada** (ADR-026). Implementado: `collection_ids` y `raw_artifact_ids` en `Provenance` y `run_id` opcional en
objetos de adquisición (ADR-033, ADR-034). Pendiente: `Run.consumed_collection_ids`, con la infraestructura de análisis.
