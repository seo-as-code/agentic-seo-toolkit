# Decisiones de arquitectura (ADR)

Formato: contexto, decisión, consecuencias, alternativas descartadas.
Estado:
- ADR-001 a ADR-024: **aceptadas e implementadas** (Fase 0, spec v3.1 + cierre técnico);
- ADR-025 a ADR-031: **aceptadas, pendientes de implementar** (cierre de la Fase 1A);
- ADR-032: **diferida**;
- ADR-033: **aceptada e implementada** (migración previa a la Fase 1B.1);
- ADR-034: **aceptada e implementada** (infraestructura de adquisición, Fase 1B.1). Implementa parte de ADR-025, ADR-026 y ADR-028.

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
  - los normalizados, `Page` y `AIVisibilityObservation` ganan `raw_artifact_id`; `Evidence` gana `raw_artifact_id` opcional;
  - `WorkflowState.available_source_ids` → `available_collection_ids`;
  - `Collector.collect(project, collection) -> list[RawArtifact]`; `Normalizer.normalize(artifact: RawArtifact)`;
  - `ingest_file(path, *, collection=...) -> RawArtifact`.
- **Compatibilidad con Fase 0:** **rompe** (nombres y significado de campos, layout de storage, schemas JSON). No hay datos reales que migrar. No se mantiene doble semántica.

### ADR-034 — Infraestructura de adquisición (Fase 1B.1: 1B.1.1–1B.1.3)
- **Contexto:** ADR-025, ADR-026 y ADR-028 fijaron el diseño de `Collection`, su provenance y la semántica de ausencia; ADR-033 implementó solo el contrato mínimo. Al contrastar la especificación de la 1B.1 con ese diseño aparecieron ocho puntos (C-A…C-H) que el usuario decidió antes de implementar.
- **Decisión:**
  - **C-A — Ciclo de vida:** `CollectionStatus = requested, acquiring, complete, partial, failed, not_attempted`. Transiciones: `requested → acquiring | not_attempted`; `acquiring → acquiring | complete | partial | failed`. Los estados terminales son definitivos. **No existe `EMPTY`**: una respuesta vacía es `complete` con un intento `ok_empty`. Se mantiene la terminología de ADR-028 (`complete`, no `succeeded`).
  - **C-B — Sin provenance en `Collection`** (se mantiene `COLLECTOR_ARCHITECTURE.md` §5.1): la collection es el ancla de la adquisición. El enlace autoritativo es `RawArtifact.collection_id`; `Collection.raw_artifact_ids` es un listado derivado. La coherencia entre ambos se comprueba en storage y en el `ReportAssembler`, no con validación cruzada en el modelo (ADR-020).
  - **C-D — Campos de `Collection` implementados:** `status`, `attempts[]` (`CollectionAttempt`: `attempt`, `at`, `outcome`, `message`), `started_at`, `finished_at`, `request_fingerprint`, `raw_artifact_ids`, además de los de ADR-033. `request` pasa a `dict[str, JsonValue]` (serializable por construcción). **Diferidos:** `mode`, `data_period`, `source_version`, `client_version`, `credential_alias`, `import_metadata`, `cost`, `coverage`/`CoverageReport`, `duplicate_of`. **`DataAvailability` diferida por completo** hasta que exista `Observation`: `CollectionStatus` (adquisición), `AcquisitionOutcome` (intento) y `DataAvailability` (dato) siguen siendo tres capas distintas.
  - **Reintentos:** son `attempts[]` numerados 1..n dentro de la misma collection; no crean collections nuevas ni cambian su identidad. Sin scheduler, backoff ni políticas de reintento.
  - **C-C — Idempotencia = reconocimiento, no fusión:** `request_fingerprint` = sha256 del JSON canónico de `source_id + capability_id + request` (claves ordenadas, sin timestamps; el proyecto no entra porque se compara dentro del store de un proyecto). El storage ofrece `find_collections_by_fingerprint` y `find_raw_artifacts_by_hash`. **Nunca** se fusionan collections ni `RawArtifact` por compartir fingerprint o hash: igual hash ≠ misma collection. Dentro de una misma collection, los bytes idénticos comparten fichero físico (`<sha256><ext>`) pero cada adquisición tiene su `RawArtifact`. Entre collections no hay deduplicación física. `duplicate_of` queda diferido.
  - **Append-only:** la revisión 1 de una collection es `requested`. Cada revisión siguiente es una transición legal, no cambia la identidad de la adquisición (`project_id`, `source_id`, `capability_id`, `requested_at`, `request`, `request_fingerprint`), no cambia `started_at` una vez fijado y solo añade intentos y raws (`check_collection_revision`, aplicada por el storage en cada `put`). Un `RawArtifact` es inmutable (solo revisión 1).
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
