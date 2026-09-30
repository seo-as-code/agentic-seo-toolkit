# Arquitectura de adquisición (Fase 1A, diseño aprobado)

> **Implementación:** ADR-033 (Source/RawArtifact), ADR-034 (ciclo de vida de Collection, 1B.1) y ADR-035
> (native crawler, contrato mínimo de collector, `CoverageReport`, 1B.2). El resto sigue siendo diseño.
>
> Estado: **diseño aprobado en el cierre de la Fase 1A** (ADR-025 a ADR-031 aceptadas,
> ADR-032 diferida; ver `DECISIONS.md`). **Nada está implementado todavía**: el código de la
> Fase 0 solo se ha cambiado en lo que exigía ADR-033 (cierre de C-1 y C-2: `Source` como proveedor,
> `Collection` mínima, `RawArtifact`, raw en `collections/<collection_id>/raw/`). El resto se implementa
> a partir de la Fase 1B.1. El estado de cada propuesta sobre la Fase 0 está en §9.

Documentos relacionados: `SOURCE_INVENTORY.md` (qué aporta cada fuente),
`SOURCE_CAPABILITY_MATRIX.md` (matriz), `SEARCH_INTELLIGENCE.md` (SERP),
`COMPETITOR_MODEL.md` (competidores), `REUSE_PLAN.md` (repos existentes).

---

## 1. Cadena canónica

```text
SOURCE → COLLECTION → RAW DATA → NORMALIZED DATA → OBSERVATION / MEASUREMENT → EVIDENCE → FINDING → DIAGNOSIS → RECOMMENDATION
```

| Concepto | Definición | Pregunta que responde | En Fase 0 | Decisión (Fase 1A) |
|---|---|---|---|---|
| **Source** | Sistema o proveedor que emite datos (GSC, Screaming Frog, DataForSEO…). **No es un fichero** | ¿quién lo dice? | la entidad `Source` de la Fase 0 hacía de raw artifact | **implementado (ADR-033):** `Source` = entidad persistida del proveedor, con `id` alineado con el catálogo de fuentes (§3, ADR-027). No sustituye a RawArtifact |
| **Capability** | Tipo de dato que una fuente sabe aportar (`search.performance`, `serp.snapshot`, `crawl.page_inventory`…) | ¿qué tipo de dato es? | no existe | catálogo estático (§3) |
| **Collection** | Una ejecución concreta de adquisición: una fuente, una capability, un conjunto de parámetros, un resultado de cobertura | ¿qué se pidió, cuándo, con qué parámetros y qué pasó? | no existe; parte está en `Run` y parte en `Source` | nueva entidad `Collection` (§4) |
| **Raw Data** | Bytes originales (respuesta de API, CSV exportado, HTML) inmutables y con hash | ¿qué respondió exactamente? | entidad `Source` (`raw_location`, `raw_hash`) | **implementado (ADR-033):** entidad **`RawArtifact`** en `collections/<collection_id>/raw/`; los campos físicos de la antigua `Source` pasaron aquí |
| **Normalized Data** | Representación canónica, determinista a partir del raw | ¿qué significa en nuestro modelo? | `SearchPerformance`, `AnalyticsData`, `CrawlResource`, `HtmlDocument` (ADR-036) | + `SERP`, `SERPResult`… (§8) |
| **Observation / Measurement** | Hecho observado o calculado sobre un sujeto (URL, query, dominio, entidad) con su **disponibilidad** | ¿qué se observó y con qué fiabilidad? | `Metric` (solo `float`) | `Observation` como abstracción general; **`Metric` se conserva** como concepto especializado (§8.3, ADR-029) |
| **Evidence** | Puntero a una observación que puede respaldar o contradecir una afirmación | ¿en qué se apoya la afirmación? | `Evidence` | sin cambios de concepto; `observation_id` en lugar de solo `metric_id` |
| **Finding** | Condición detectada por una regla | ¿qué está pasando? | `Finding` | sin cambios |
| **Diagnosis** | Explicación propuesta | ¿por qué? | `Diagnosis` | sin cambios |
| **Recommendation** | Acción propuesta y verificable | ¿qué hacemos? | `Recommendation` | sin cambios |

Ejemplos de trazabilidad completa:

```text
Screaming Frog (Source) · crawl.page_inventory (Capability)
  → Collection col_… (export "internal_html", 2026-10-01, SF versión X, config de crawl hash H)
  → RawArtifact (CSV, sha256)
  → CrawlResource / HtmlDocument (normalized, ADR-036)
  → Observation: status_code=404 en URL u, observado como destino de un enlace interno desde v
  → Evidence (nature=observational, origin=normalizer)
  → Finding TECH.BROKEN_INTERNAL_LINK → Diagnosis → Recommendation

DataForSEO (Source) · serp.snapshot (Capability)
  → Collection col_… (query set QS v3, google.es, es, mobile, Madrid, 2026-10-01)
  → RawArtifact (JSON por tarea, sha256)
  → SERP + SERPResult (normalized)
  → Observation: domain d en top 10 para 34/120 queries (competitor presence)
  → Evidence → Finding COMP.OBSERVED_COMPETITOR_CANDIDATE → Diagnosis → Recommendation
```

---

## 2. Principios de adquisición

1. **Evidencia antes que integración.** Una fuente entra solo si responde a una pregunta del
   dominio que ninguna fuente ya integrada responde igual de bien (ver matriz).
2. **Raw siempre.** Toda respuesta se conserva byte a byte con hash antes de normalizar. La
   normalización es una función pura `raw → canónico`: se puede repetir sin volver a llamar a la API.
3. **Reproducibilidad = repetir desde el raw**, no volver a pedir los datos. Las fuentes
   externas no son reproducibles en el tiempo (las SERPs cambian, GSC recalcula, CrUX rota cada día).
4. **La ausencia es un dato con tipo.** "0", "sin filas", "no se pudo obtener" y "la fuente no
   lo ofrece" son cosas distintas y se modelan distinto (§6).
5. **Tipo de medición explícito.** Campo, laboratorio, interpretación de Google, validación,
   estimación de terceros y observación de SERP no se mezclan (§7).
6. **Separar credenciales de adquisición.** Los collectors reciben credenciales de un
   proveedor inyectado; ni los modelos ni el raw ni el provenance contienen secretos.
7. **Collectors tontos.** Un collector pide, pagina, reintenta, guarda raw y registra la
   cobertura. No interpreta, no filtra por relevancia y no calcula métricas.
8. **Fixture/mock + API real; las credenciales no son requisito actual.**
   - Todo collector o adapter se diseña con un transporte intercambiable: primero se valida con fixtures sintéticos, exports disponibles o datos de prueba; después con la API real mediante integration tests.
   - Hoy **no** hay credenciales de DataForSEO, JetOctopus, Uberall ni Google Business Profile, ni licencia de pago de Screaming Frog, y **no son necesarias** para avanzar.
   - No se crean credenciales, no se añaden secretos y ninguna API externa es dependencia obligatoria.
   - Screaming Frog se valida con los exports de la versión disponible (**19.8 gratuita**), sin suponer funciones de pago.

---

## 3. Source frente a Capability

Relación **N:M**. Una fuente aporta varias capabilities, y una capability puede venir de varias fuentes:

```text
crawl.page_inventory   ← Screaming Frog, JetOctopus, Native crawler
crawl.link_graph       ← Screaming Frog, JetOctopus, Native crawler
log.bot_activity       ← JetOctopus (logs), logs de servidor/CDN (futuro)
index.google_status    ← URL Inspection, GSC Page indexing (export/UI), JetOctopus (vía GSC)
search.performance     ← GSC (Search Analytics), JetOctopus (vía GSC)
serp.snapshot          ← DataForSEO SERP API, otros proveedores SERP (futuro)
search.demand          ← DataForSEO Keywords Data (Google Ads), GSC (impresiones: demanda observada propia)
search.market_estimate ← DataForSEO Labs (base de datos propia del proveedor: estimaciones)
perf.field             ← CrUX API, CrUX History API, PSI (bloque loadingExperience)
perf.lab               ← Lighthouse, PSI (bloque lighthouseResult)
structured_data.validation ← Rich Results / Schema validation (VERIFICATION_REQUIRED: sin API pública verificada)
local.listing          ← Google Business Profile, Uberall, DataForSEO Business Data
local.reviews          ← Google Business Profile, Uberall, DataForSEO Business Data (Google, Trustpilot, Tripadvisor)
local.performance      ← GBP Performance API, Uberall insights
web.mention            ← Web Search (proveedor por decidir)
ai.answer              ← GEO Gauntlet (manual), DataForSEO AI Optimization (LLM Responses / LLM Scraper), proveedores LLM (Fase 5)
```

**Decisión (ADR-027, antes P03):** dos catálogos estáticos versionados en YAML, igual que
`catalog/finding_codes.yaml`, **no** entidades en storage. Los tipos en código son pocos y
estables: añadir un proveedor es añadir una entrada de catálogo, no un valor de enum.

- `catalog/sources.yaml` → `SourceDescriptor`: `id`, `vendor`, `access_mode`
  (`api` | `export` | `crawl` | `manual` | `scrape`), `auth` (`oauth` | `service_account` |
  `api_key` | `none`), `cost_model`, `terms_notes`, `capabilities[]`.
- `catalog/capabilities.yaml` → `Capability`: `id`, `measurement_kind` (§7), `canonical_models[]`,
  `subject_kind` (url | query | domain | entity | location | prompt), `absence_semantics`
  (qué significa "no hay fila", §6).

`models.enums.SourceType` no se amplía con cada proveedor (H-6 aprobada en forma de
catálogo). Su papel exacto (clave corta alineada con `SourceDescriptor.id` o retirada
gradual) se concreta al implementar el catálogo; en la Fase 1A no se cambia.

---

## 4. Project, Source, Collection y Run: análisis

### 4.1 Lo que hay en la Fase 0

- `Run`: ejecución con `project_id`, periodo, `config_snapshot_hash`, `code_version` y estado.
  Está pensado como "recoger + analizar" en un solo paso.
- *(Estado de la Fase 0, ya migrado por ADR-033)* `Source` (entidad): en realidad era un **artefacto raw** (`raw_location`, `raw_hash`,
  `collected_at`, `run_id`), no el proveedor.
- `Provenance.run_id`: obligatorio y singular (OI-003).

### 4.2 Por qué no basta

| Caso | Problema con el modelo actual |
|---|---|
| Crawl de Screaming Frog reutilizado en varias auditorías | el raw queda atado al `run_id` del primer uso; un segundo run no puede citarlo sin mezclar runs (`compose_provenance` lo rechaza) |
| GSC paginado (25.000 filas por página) | N respuestas = N raws, sin nada que las agrupe como "una petición lógica" con su estado de cobertura |
| DataForSEO: 500 queries × 1 tarea cada una | 500 raws; no hay dónde registrar "487 OK, 9 rate-limited, 4 errores" |
| CrUX origin + 3 form factors, uno sin datos suficientes | "sin datos" no es un raw fallido ni un valor 0; hoy no se puede representar |
| Comparar el periodo actual con el anterior (dos colecciones GSC) | el informe tiene 2 runs; su provenance solo admite uno (OI-003) |
| Crawl de JetOctopus programado por el proveedor | la adquisición la ejecuta el proveedor, no nosotros; nuestra "collection" es una importación de algo que ya se ejecutó |
| Medición GEO con 5 repeticiones por prompt | la unidad lógica es "prompt × motor × repetición", no un fichero |

### 4.3 Decisión (ADR-025 y ADR-026, antes P01 y P02): separar Collection de Run

```text
Project
  ├── Collection (1..n)          adquisición: 1 Source × 1 capability × 1 configuración
  │     ├── source_id            → Source (proveedor, catálogo)
  │     └── RawArtifact (0..n)   cada respuesta, página o fichero físico adquirido
  │           └── entidades normalizadas (SearchPerformance, SERP, CrawlResource…)
  └── Run (1..n)                 ejecución de análisis: consume collections y produce
                                 Observations / Evidence / Findings
        └── consumed_collection_ids[]
```

- Collection = "qué datos adquirimos"; Run = "qué análisis ejecutamos sobre esos datos".
- Diagrama completo de la arquitectura objetivo: `ARCHITECTURE.md` §8.

- **Collection** es independiente de Run. Tiene su propio ciclo de vida y se puede reutilizar
  en varios runs (el crawl de SF de la semana pasada, una colección de SERPs mensual).
- **Run** pasa a significar solo "ejecución de análisis". Un run declara qué colecciones consume.
  Las observaciones, la evidencia y los findings pertenecen a un único run.
- **Provenance** de datos normalizados: ancla en `collection_id` (qué adquisición) +
  `raw_artifact_ids`. Provenance de análisis: `run_id` + `collection_ids` consumidas.

**Efecto sobre OI-003 (alternativa A aprobada, ADR-026):**
- lo que cruza periodos o fuentes es una **multi-collection** dentro de **un** run de análisis (p. ej. un run de comparación consume la colección GSC de septiembre y la de agosto);
- el caso realmente multi-run (un `AuditReport` que agrega runs distintos) usa los `run_ids` del manifiesto, que ya existen;
- `Provenance` incorpora `collection_ids: list[str]`, y `run_id` es opcional solo en objetos de adquisición (`Collection`, `RawArtifact`, normalizados).
- Ubicación de cada campo: §5.1. **Implementado parcialmente** (ADR-033, ADR-034); falta `Run.consumed_collection_ids`.

### 4.4 Collection (modelo aprobado)

> **Implementado:** ADR-033 (`id`, `revision`, `project_id`, `source_id`, `capability_id`, `requested_at`,
> `request`, `metadata`) y ADR-034 (`status`, `attempts[]`, `started_at`, `finished_at`, `request_fingerprint`,
> `raw_artifact_ids`). **Diferidos** hasta que los collectors los necesiten: `mode`, `data_period`/`data_as_of`,
> `source_version`, `client_version`, `credential_alias`, `import_metadata`, `coverage`, `cost`, `duplicate_of`.
> `Collection` **no** lleva `provenance` (§5.1). `CollectionAttempt` implementado: `attempt`, `at`, `outcome`,
> `message` (`http_status` y `retry_after` diferidos).

| Campo | Propósito |
|---|---|
| `id`, `revision` | entidad con revisiones (estado `running → completed/partial/failed`) |
| `project_id` | |
| `source_id` | `SourceDescriptor.id` (p. ej. `gsc`, `dataforseo`) |
| `capability_id` | p. ej. `search.performance`, `serp.snapshot` |
| `mode` | `pull_api` \| `import_export` (SF, JetOctopus exports) \| `crawl` \| `manual_entry` |
| `request` | parámetros canónicos (sin secretos): endpoint, versión de API, dimensiones, filtros, rango de fechas, query set + versión, locale/device… |
| `request_fingerprint` | sha256 del JSON canónico de `source_id + capability_id + endpoint + api_version + request` |
| `requested_at`, `started_at`, `finished_at` | |
| `data_period` / `data_as_of` | periodo que describen los datos (GSC: fechas; CrUX: `collectionPeriod`) frente a cuándo se pidieron |
| `source_version` | versión de la API o de la herramienta (Screaming Frog 19.8, `searchconsole v1`, DataForSEO `v3`) |
| `client_version` | versión del collector (`code_version`) y de la librería cliente |
| `credential_alias` | identidad de acceso **no secreta** (p. ej. `gsc-sa-audits`), para explicar diferencias de permisos |
| `import_metadata` | solo para `mode = import_export`: `export_type`, `tool_version`, `tool_license` (`free` \| `paid`: en SF cambia qué columnas pueden tener datos), `ui_language`, `data_timezone`, `tool_config_ref` (config exportada del crawl o funciones activas), `header_fingerprint`. Motivo: un export real de Screaming Frog no se describe a sí mismo (sin tipo, versión, idioma ni zona horaria; ver `SOURCE_INVENTORY.md` A.5.1, SF-3, SF-7, SF-10 y SF-11). Requisitos revisados para SF (modo de rendering, modo de crawl, límites, configuración de extracción y de robots; obligatorio frente a `unknown`): `specifications/SF_INTEGRATION.md` §24. Principios: **ADR-038**; estructura: **ADR-038 enmienda A1** (OD-1 V2: sobre genérico + catálogo por fuente; estados `known`/`unknown`/`not_applicable`; base `declared`/`artifact_verified`). **Esta lista de la Fase 1A queda superada:** en OD-1 V2, `ui_language` y `header_fingerprint` **no** son campos declarados: se derivan del RAW al identificar el esquema del export (`TransformationStep.parameters`). `ui_language` es el idioma de la interfaz de SF, no el del sitio. No implementado |
| `status` | `CollectionStatus` (§6.1) |
| `coverage` | `CoverageReport` (§6.2) |
| `attempts[]` | `CollectionAttempt`: `at`, `outcome` (`AcquisitionOutcome`), `http_status`, `retry_after`, `message` (sin secretos) |
| `raw_artifact_ids[]` | respuestas o páginas guardadas |
| `cost` | unidades del proveedor (USD en DataForSEO, cuota consumida en Google) |
| `duplicate_of` | si la respuesta canónica es idéntica a otra collection (§5) |
| `schema_version` | |

---

## 5. Idempotencia y reproducibilidad

| Elemento | Regla |
|---|---|
| `collection_id` | nuevo por **cada** intento lógico de adquisición; nunca se reutiliza aunque el fingerprint coincida |
| `request_fingerprint` | determinista; excluye secretos, timestamps de la petición e ids de tarea del proveedor |
| `raw_hash` | sha256 de los bytes guardados, tal cual |
| `response_hash` | sha256 del contenido canónico de la respuesta **sin campos volátiles** (DataForSEO `id`, `time`, `cost`; cabeceras; `datetime` si se decide). Lo define el normalizer de cada fuente, que declara qué campos son volátiles |
| `data_as_of` | "de cuándo son los datos", distinto de `requested_at` |
| `source_version` / API version | obligatoria si la fuente la expone; si no, `unknown` explícito |
| `code_version` | git SHA del toolkit (deuda de la Fase 0: hoy es la versión del paquete) |
| `schema_version` | del modelo normalizado resultante |
| **Deduplicación** | **Reconocimiento, nunca fusión (ADR-034).** Se reconocen collections con igual `request_fingerprint` y raws con igual `raw_hash`, pero igual hash ≠ misma collection: cada adquisición conserva su collection, su `RawArtifact` y su procedencia. Dentro de **una** collection, los bytes idénticos comparten fichero físico (`<sha256><ext>`) con `RawArtifact` distintos; entre collections no hay deduplicación física. `duplicate_of` (igual fingerprint **y** igual `response_hash`) queda **diferido**; no hay política global de deduplicación entre collections |
| **Colecciones repetidas** | mismo fingerprint y distinta respuesta = **dos observaciones distintas en el tiempo**; nunca se sobrescribe. Es la base para medir volatilidad (SERPs, respuestas de IA) |
| **Reintentos** | dentro de una collection: `attempts[]`; no crean collections nuevas |
| **Paginación** | una collection, N raws ordenados (`page_index`); la cobertura indica si se llegó al final |
| **Reproceso** | normalizar de nuevo desde el raw con otra versión del normalizer crea entidades normalizadas nuevas (nueva provenance); nunca muta las anteriores |

Con esto se puede responder: qué fuente respondió (`source_id` y `source_version`), qué se
pidió (`request`), cuándo (`requested_at` y `data_as_of`), con qué parámetros
(`request_fingerprint`) y qué se recibió (`raw_hash` y `response_hash`).

### 5.1 Provenance: qué campos lleva cada tipo de objeto (ADR-026)

Cadena que se debe poder reconstruir:

```text
Source → Collection → RawArtifact → Normalization → Observation → Evidence → Finding → Diagnosis → Recommendation
```

| Objeto | Naturaleza | `collection_ids` | `run_id` | `raw_artifact_ids` | `transformation steps` |
|---|---|---|---|---|---|
| `Collection` | adquisición | — (es la collection) | **no** | los suyos (`Collection.raw_artifact_ids`) | — (registra request, intentos y cobertura) |
| `RawArtifact` | adquisición | su collection (`collection_id`) | **no** | — (es el raw) | paso `collector` (o import) |
| normalizados (`SearchPerformance`, `AnalyticsData`; futuros `SERP`, `SERPResult`, `CrawlResource`…) | adquisición | sí (1 normalmente) | **no** (validado en el modelo) | sí (`provenance.raw_artifact_ids` + campo `raw_artifact_id`) | `collector` + `normalizer` |
| `Observation` | análisis | sí (todas las consumidas) | **sí** | heredados | … + `analyzer` |
| `Evidence` | análisis | sí | **sí** | heredados | … + `rule` / `analyzer` |
| `Finding` | análisis | sí | **sí** (`Finding.run_id` ya existe) | heredados | … + `rule` |
| `Diagnosis`, `Recommendation` | decisión | vía findings y evidencia citados (referencias por id) | vía findings | — | `human` / `llm` (futuro) |
| `AuditReport` | informe | — | `run_ids` fijados en el manifiesto | — | paso `reporter` (ADR-023) |

Los objetos de decisión no duplican la provenance de adquisición: se trazan por referencias
(`supporting_finding_ids`, `EvidenceLink`) y el `ReportAssembler` reconstruye la cadena.

### 5.2 Validación: modelo frente a ensamblado (se mantiene ADR-020)

| Nivel | Qué valida | Ejemplos | Dónde |
|---|---|---|---|
| **Modelo** (local, Pydantic) | solo información del propio objeto | `period.start <= period.end`; `confidence ∈ [0,1]`; ids obligatorios presentes; `value is None ⇔ availability ∉ {observed, zero_value}`; `finished_at` en estados terminales | validadores del modelo |
| **Ensamblado / informe** (requiere consultar otros objetos) | referencias y coherencia entre objetos | el Run existe; la Collection existe; la Evidence referenciada existe; fechas coherentes (preregistro antes de los runs de tratamiento); todas las referencias se resuelven | `ReportAssembler` y futuros validadores de ensamblado |

**No se introduce lógica de repositorio o de almacenamiento dentro de los modelos Pydantic.**

---

## 6. Cobertura y ausencia de datos

Hay dos niveles que no se deben confundir: **la adquisición** (¿pudimos preguntar?) y
**el dato** (¿qué dijo la fuente sobre este sujeto?).

### 6.1 `CollectionStatus` (nivel adquisición)

> **Implementado (ADR-034)** con dos estados no terminales previos: `requested` (creada) y `acquiring`
> (en curso). Transiciones: `requested → acquiring | not_attempted`; `acquiring → complete | partial | failed`.
> No hay estado "empty": una respuesta vacía es `complete` + intento `ok_empty`.

| Estado | Significado |
|---|---|
| `complete` | se obtuvo todo lo pedido; la cobertura declarada es total |
| `partial` | se obtuvo una parte (paginación cortada, algunas tareas fallaron, límite de filas de la fuente alcanzado) |
| `failed` | no se obtuvo nada utilizable |
| `not_attempted` | la fuente está configurada pero no se ejecutó (desactivada, sin credenciales) |

### 6.2 `AcquisitionOutcome` (por intento, tarea o página)

> **Implementado (ADR-034)** como `CollectionAttempt.outcome`. **`CoverageReport` implementado (ADR-035)**, con
> `skipped_units` (`SkipReason`) además de lo descrito abajo. Para `http.*` y `crawl.*`, un estado HTTP recibido
> (incluidos 4xx y 5xx del sitio) es un **dato**, no un `AcquisitionOutcome`: `source_unavailable` significa
> DNS, conexión o TLS, no un 5xx del sitio auditado.

`ok`, `ok_empty` (respuesta válida con 0 filas), `rate_limited`, `quota_exceeded`,
`auth_failed`, `permission_denied`, `timeout`, `source_unavailable` (5xx, DNS),
`malformed_response` (no parsea o no cumple el esquema esperado; en fuentes `import_export`, un esquema de export
no identificado **no** es `malformed_response`: es un rechazo de la interpretación, registrado en un
`NormalizationOutcome` `rejected`, y la Collection no cambia — ADR-039), `not_found` (el sujeto no
existe para la fuente: CrUX sin registro, propiedad GSC inexistente), `unsupported_request`
(la fuente no soporta esa combinación de parámetros), `cancelled`.

`CoverageReport`: `expected_units` y `obtained_units` (queries, páginas, URLs, tareas),
`failed_units[]` con su outcome, `truncated: bool` + `truncation_reason` (p. ej.
`rowLimit_reached`, `source_top_rows_only`), `known_gaps[]` (texto, p. ej. "GSC omite
consultas anonimizadas").

### 6.3 `DataAvailability` (nivel dato u observación)

> **Diferido (ADR-034):** se implementa con `Observation` (ADR-029); no se crea un enum sin consumidor.

| Valor | Significado | Ejemplo |
|---|---|---|
| `observed` | la fuente dio un valor (distinto de cero) | 120 clics |
| `zero_value` | la fuente afirma explícitamente que el valor es 0 | GSC: fila con `clicks = 0` e `impressions = 350` |
| `no_data` | se preguntó con éxito y la fuente no devolvió fila para este sujeto | la query q no aparece en el export de GSC (**no** equivale a 0 impresiones: puede estar anonimizada o fuera del top de filas) |
| `insufficient_data` | la fuente indica que la muestra no alcanza su umbral | CrUX sin datos para una URL o form factor por poco tráfico |
| `not_available` | no pudimos obtenerlo (fallo de adquisición) | collection `partial` o `failed` para ese sujeto |
| `not_applicable` | la métrica no aplica al sujeto | hreflang en un sitio monolingüe; INP en un recurso no HTML |
| `not_supported` | la fuente no proporciona ese dato | Screaming Frog no da hits de Googlebot; GSC no da el volumen de búsqueda de mercado |

**Reglas de uso (contrato para rules/analyzers):**

1. Un finding de ausencia ("no aparece", "no tiene tráfico", "no es visible") solo se
   puede emitir con `zero_value`, o con `no_data` **y** `CollectionStatus == complete`
   **y** una capability cuya `absence_semantics` permita interpretar la falta de fila
   (p. ej. una SERP completa hasta `depth = 100`: el dominio no está en el top 100).
2. `not_available`, `not_supported` e `insufficient_data` **nunca** generan findings de
   ausencia. Como mucho generan una limitación del informe (`AuditReport.limitations`).
3. Toda agregación declara cuántos sujetos quedaron fuera por cada valor de disponibilidad.
4. "0 resultados" (`ok_empty` + `zero_value`), "no pudimos obtenerlo" (`not_available`) y
   "la fuente no lo ofrece" (`not_supported`) se muestran distinto en los informes.
5. **Celda vacía en un export ≠ ausencia.** El export real de Screaming Frog trae columnas
   100 % vacías porque la función no estaba activada o no se ejecutó (Link Score,
   semiduplicados, ortografía). El normalizer decide por columna, con la config del crawl:
   función inactiva → `not_available`; función activa y celda vacía → `no_data` u `observed`
   "sin valor", según la semántica de la columna (p. ej. directivas vacías = "sin directiva").
   Ambos casos exigen **conocer** la configuración. Si es desconocida (la documentación de SF no fija los valores
   por defecto de la extracción), no se aplica ninguno: el campo es `not_available(configuration_unknown)`
   (ADR-036 enmienda A2.1; decidido, no implementado). Detalle: `specifications/SF_INTEGRATION.md` §19.

---

## 7. Tipos de medición (no mezclar)

`measurement_kind` obligatorio en cada observación (propuesta H-4):

| Tipo | Qué es | Fuentes |
|---|---|---|
| `field` | datos de usuarios reales, agregados por el proveedor | CrUX API, CrUX History, PSI `loadingExperience` / `originLoadingExperience` |
| `lab` | ejecución sintética en un entorno controlado | Lighthouse, PSI `lighthouseResult` |
| `google_interpretation` | cómo Google dice que ve o trata una URL | URL Inspection (`indexStatusResult`, `googleCanonical`, `coverageState`…), GSC Page indexing |
| `validation` | conformidad con una especificación | Rich Results / validación de datos estructurados, validación de schema.org |
| `search_reported` | métricas que el buscador informa sobre el propio sitio | GSC Search Analytics, GBP Performance |
| `serp_observation` | lo que se vio en una SERP concreta, desde un punto de vista concreto | DataForSEO SERP API |
| `third_party_estimate` | modelo o base de datos de un tercero (no es una observación directa) | DataForSEO Labs (ranked keywords, traffic estimation, competitors), volumen de Google Ads (agregado y redondeado por Google) |
| `crawl_observation` | lo que devolvió el servidor a nuestro crawler | Screaming Frog, JetOctopus crawl, native crawler |
| `log_observation` | lo que hicieron los bots reales en el servidor | JetOctopus logs, logs de servidor/CDN |
| `analytics` | comportamiento medido en el sitio | GA4 |
| `listing_observation` | estado de fichas y directorios | GBP, Uberall |
| `web_evidence` | contenido encontrado en webs de terceros | Web Search + fetch |
| `ai_answer` | respuesta de un sistema de IA a un prompt | GEO Gauntlet, AI Optimization API, proveedores LLM |

Una misma respuesta puede contener dos tipos. PSI devuelve campo **y** laboratorio en el
mismo JSON: un solo raw, dos familias de observaciones con `measurement_kind` distinto.
Una regla solo puede comparar observaciones del mismo tipo, salvo que un analyzer
documente explícitamente la comparación (p. ej. "diferencia entre LCP de campo y de laboratorio").

---

## 8. Modelos nuevos propuestos

Criterio: solo se crea un modelo si el dato no cabe en un modelo existente sin perder
semántica, o si necesita una identidad propia para que la evidencia lo cite. Cada propuesta
responde a las 8 preguntas: problema, por qué no encaja, relaciones, ciclo de vida,
provenance, evidencia, storage e informes.

### 8.1 `Collection` (entidad, necesaria) — §4.4
1. **Problema:** registrar qué se pidió, cómo acabó y con qué cobertura.
2. **Por qué no encaja:** `Run` es análisis y `Source` es un fichero; ninguno tiene request ni cobertura.
3. **Relaciones:** Project 1:N Collection; Collection 1:N RawArtifact; Run N:M Collection (`consumed_collection_ids`).
4. **Ciclo de vida:** revisiones `running → complete | partial | failed`; `duplicate_of`.
5. **Provenance:** es la raíz de la provenance de todo lo normalizado.
6. **Evidencia:** la evidencia cita observaciones; la collection aparece en su cadena y en las limitaciones del informe.
7. **Storage:** `objects/Collection/`; el raw vive en `collections/<collection_id>/raw/` (ADR-033, implementado).
8. **Informes:** sección de cobertura por fuente; alimenta `limitations` automáticamente.

### 8.2 `RawArtifact` (entidad nueva; ADR-025, implementada en ADR-033)
1. **Problema:** hace falta representar el fichero u objeto físico adquirido sin confundirlo con el proveedor (Source) ni con la adquisición (Collection).
2. **Por qué no encaja:**
   - `Source` significa proveedor y **no se renombra** (H-1 aprobada en esta forma);
   - la entidad `Source` de la Fase 0 hacía el papel de raw artifact; **ADR-033** movió sus campos físicos a `RawArtifact` y redefinió `Source` como proveedor.
3. **Relaciones (implementado):** `collection_id`, `source_id` (proveedor), `raw_location`, `raw_hash`, `acquired_at`, `content_type`, `original_name`, `size_bytes`. Diferidos (ADR-034): `page_index`, `response_hash`.
4. **Ciclo de vida:** inmutable (revisión 1 siempre).
5–8. Provenance: paso `collector`. Evidencia: origen de toda la cadena. Storage: raw + objeto JSONL. Informes: no directo.

### 8.3 `Observation` (entidad, aprobada con precisión; ADR-029)

> **Precisión aprobada:** `Observation` es la abstracción general de medición u observación,
> pero **`Metric` no se elimina**: se conserva como concepto semántico o especializado
> (medición numérica con significado y unidad definidos) cuando proceda. El mecanismo concreto
> (especialización, vista tipada o catálogo de métricas) se decide al implementar
> `Observation`. Donde este apartado dice "sustituye", léase "generaliza".
1. **Problema:**
   - `Metric.value: float` no admite observaciones categóricas (status 404, canonical distinto, feature presente, veredicto de URL Inspection);
   - no tiene disponibilidad (§6.3) ni tipo de medición (§7).
2. **Por qué no encaja:** añadir todo eso a `Metric` la convierte en otra cosa; mejor
   renombrarla y ampliarla que tener dos modelos casi iguales.
3. **Relaciones y campos:**
   - `subject` (`kind` url/query/domain/entity/location/prompt/serp + `key`), `property` (nombre del catálogo), `value: JsonValue | None`, `unit?`;
   - `availability: DataAvailability`, `measurement_kind`, `period` o `observed_at`, `dimensions`;
   - `collection_ids[]`, `provenance`.
   - `value is None` si y solo si `availability ∉ {observed, zero_value}`.
4. **Ciclo de vida:** inmutable.
5. **Provenance:** compuesta desde el normalizado (como `Metric` hoy).
6. **Evidencia:** `Evidence.observation_id` (sustituye o complementa a `metric_id`).
7. **Storage:** es el mayor volumen del sistema. El almacenamiento columnar (ADR-032) está **diferido**: por ahora JSONL.
8. **Informes:** los informes muestran observaciones con su disponibilidad; nunca un 0 inventado.
- **Alternativa descartada:** `CrawlObservation`, `LogObservation`, `PerformanceObservation`
  como modelos separados. Duplican estructura. La diferencia está en `measurement_kind` y
  en el catálogo de `property`, no en la forma.

### 8.4 Search Intelligence: `SearchQuery`, `QuerySet`, `SERP`, `SERPResult` (necesarios)
Detalle en `SEARCH_INTELLIGENCE.md`. Resumen: `SearchQuery` y `QuerySet` son entidades
con identidad y versión; `SERP` es la instantánea normalizada de una respuesta;
`SERPResult` es cada elemento con rank y tipo, con id determinista `serp_id#index`.
**`SERPFeature` NO es una entidad:** es un tipo canónico (catálogo) de `SERPResult` más
observaciones derivadas (presencia y propiedad de la feature).

### 8.5 Competidores: `DeclaredCompetitor`, `CompetitorCandidate` (necesarios)
Detalle en `COMPETITOR_MODEL.md`. `CompetitorObservation` **no** es un modelo aparte: son
`Observation`s con sujeto `domain` o `entity` y propiedades de presencia y overlap.

### 8.6 Crawl y logs: `CrawlResource`, `LinkEdge` (a decidir en Fase 1B)
- `Page` (Fase 0) sirve para el snapshot on-page de una URL HTML. Un crawl produce además
  recursos no HTML (imágenes, CSS, PDF), redirecciones y **aristas** de enlace (origen,
  destino, anchor, posición, nofollow).
- *(Histórico, sustituido por ADR-036)* **Propuesta de la Fase 1A:** `CrawlResource` (cualquier URL descubierta:
  status, content type, redirect target, indexabilidad, profundidad) + `LinkEdge` (grafo). `Page` queda como
  vista on-page de un `CrawlResource` HTML. ADR-036 la sustituyó: la indexabilidad no es un hecho normalizado (D-1h),
  `LinkEdge` no se persiste y `Page` se eliminó.
- Los logs **no** necesitan entidad propia: son `Observation`s agregadas (hits por URL, bot,
  día y status) con `measurement_kind = log_observation`. Las líneas de log crudas se quedan en raw.
- **D-1 decidida en ADR-036 (1B.3a):** `CrawlResource` + `HtmlDocument` (+ `Link`); `LinkEdge` es análisis
  (no se persiste); el modelo `Page` queda sustituido por `HtmlDocument` para los snapshots de crawl.
- *(Histórico)* Decisión pendiente D-1: si `CrawlResource` sustituye a `Page` o conviven. Sigue abierta tras la 1B.2
  (ADR-035, solo adquisición); se decide antes de la 1B.3, porque afecta también a Screaming Frog.

### 8.7 Local y entidades: `Listing` (a decidir)
- Una ficha de un directorio (GBP, Uberall por directorio) con NAP, categorías, horario,
  estado de sincronización y URL. Hoy no hay modelo.
- Las reviews son `Observation`s agregadas (rating, recuento, distribución); las reviews
  individuales solo si hacen falta como evidencia textual (PII: nombres de autores, ver
  `DATA_GOVERNANCE.md`).
- **Decisión pendiente D-2.**

---

## 9. Decisiones sobre la Fase 0 (estado tras la revisión de la Fase 1A)

Se aplican a partir de la Fase 1B.1. Implementado hasta ahora: ADR-033 (Source, RawArtifact, raw por collection) y ADR-034 (ciclo de vida de Collection, intentos, fingerprint, aislamiento).

| Id | Propuesta original | Estado | Decisión final |
|---|---|---|---|
| H-1 | renombrar la entidad `Source` → `RawArtifact` | **modificada** | **no** se renombra `Source`. Source = proveedor; `RawArtifact` es una entidad nueva; `Collection` es la adquisición (ADR-025). Migración de la Fase 0 **hecha en ADR-033** (C-2 cerrado) |
| H-2 | entidad `Collection` + `CollectionStatus`, `AcquisitionOutcome`, `CoverageReport` | **aprobada** | ADR-025, ADR-028 |
| H-3 | el raw pertenece a la collection | **aprobada e implementada** | ADR-025; `collections/<collection_id>/raw/` (ADR-033, C-1 cerrado) |
| H-4 | `Metric` → `Observation` | **aprobada con precisión** | `Observation` generaliza; **`Metric` se conserva** como concepto especializado (ADR-029) |
| H-5 | `Provenance` + `collection_ids`; `run_id` opcional en adquisición | **aprobada** (alternativa A de OI-003) | ADR-026 |
| H-6 | ampliar el enum `SourceType` | **aprobada en forma de catálogo** | catálogos de sources y capabilities; tipos pequeños y estables; el enum no se amplía (ADR-027) |
| H-7 | `Run` = solo análisis + `consumed_collection_ids` | **aprobada** | ADR-025 |
| H-8 | `ProducerType` sin cambios | **confirmación (no es un cambio estructural)** | se mantiene el modelo existente; `REPORTER` produce `AuditReport`, no `Evidence` (ADR-023) |

---

## 10. ADRs (registradas en `DECISIONS.md`)

| ADR | Antes | Decisión | Estado |
|---|---|---|---|
| ADR-025 | P01 | Collection separada de Run; Source, Collection y RawArtifact como tres capas | aceptada |
| ADR-026 | P02 | Provenance basada en collections (OI-003, alternativa A) | aceptada |
| ADR-027 | P03 | Catálogos de sources y capabilities | aceptada |
| ADR-028 | P04 | Semántica de ausencia y disponibilidad | aceptada |
| ADR-029 | P05 | Observation como abstracción general; Metric se conserva | aceptada |
| ADR-030 | P06 | Modelo SERP (`SearchQuery`, `QuerySet`, `SERP`, `SERPResult`; features como tipos) | aceptada |
| ADR-031 | P07 | Competidores declarados frente a observados; sin umbrales productivos | aceptada |
| ADR-032 | P08 | Almacenamiento columnar (Parquet/DuckDB) | **diferida** |
| ADR-033 | C-1, C-2 | Source = proveedor persistido; raw en `collections/<collection_id>/raw/`; `source_id` = proveedor | aceptada e **implementada** |

---

## 11. Impacto en storage y reporting

- **Volumen estimado** (orden de magnitud, sin verificar con datos reales):
  - GSC `page × query × date × device × country`: 10⁵–10⁷ filas por propiedad y trimestre;
  - SERPs: 1.000 queries × 100 resultados × 4 colecciones al mes ≈ 4·10⁵ `SERPResult` al mes;
  - crawl: 10⁴–10⁶ `CrawlResource` + 10⁵–10⁷ `LinkEdge`.

  El layout de la Fase 0 (un fichero JSONL por entidad) no escalará a esos volúmenes.
- **Decisión (ADR-032): diferida.**
  - No se introducen Parquet, DuckDB ni pyarrow.
  - Se mantiene JSONL con revisiones append-only (`id` + `revision`, sin sobrescribir; contrato `get()` y `get(revision)`) y el raw organizado por adquisición.
  - Se revisará con volumen real y patrones de acceso. El riesgo de escala queda aceptado como deuda técnica.
- **Reporting:**
  - sección obligatoria de **cobertura** por collection (estado, unidades, truncado, huecos conocidos);
  - las limitaciones se derivan automáticamente de `partial`/`failed`/`not_supported`;
  - en las tablas se distinguen "0", "sin datos" y "no disponible".

---

## 12. Plan de tests de contrato (diseño; sin conexiones externas)

Todos funcionan con **fixtures grabados** (raws sintéticos o anonimizados) y transportes
falsos. Ningún test hace red (un test de arquitectura lo verificará bloqueando `socket`).

| # | Test | Qué verifica |
|---|---|---|
| T-01 | raw preservation | los bytes guardados = los recibidos (`raw_hash`); normalizar no altera el raw |
| T-02 | provenance | toda entidad normalizada llega a `Collection` → `RawArtifact` → `source_id` + `request_fingerprint` |
| T-03 | schema version | la collection y lo normalizado registran `schema_version`; un raw de esquema desconocido → `malformed_response` (en fuentes `import_export`: `NormalizationOutcome` `rejected`, ADR-039), no excepción silenciosa |
| T-04 | deterministic normalization | mismo raw + misma versión del normalizer → mismas entidades (salvo ids, que se derivan de forma determinista del raw) |
| T-05 | idempotency | repetir la normalización de una collection no duplica entidades |
| T-06 | duplicate collection | mismo fingerprint + mismo `response_hash` → `duplicate_of`; distinto `response_hash` → dos observaciones temporales |
| T-07 | partial collection | la página 3 de 5 falla → `partial`; la cobertura lista las unidades fallidas; lo obtenido se normaliza; los sujetos afectados → `not_available` |
| T-08 | missing data | GSC sin fila para una query → `no_data`, nunca `zero_value`; CrUX sin registro → `insufficient_data` |
| T-09 | invalid source response | JSON truncado o sin campos obligatorios → `malformed_response`, raw conservado, nada normalizado |
| T-10 | timeout | transporte falso que agota el tiempo → intento `timeout`; se respetan los reintentos; el estado final es coherente |
| T-11 | authentication failure | 401/403 → `auth_failed` / `permission_denied`, sin reintentos, sin secretos en mensajes ni logs |
| T-12 | rate limit | 429 con `Retry-After` → espera simulada (reloj falso) y reintento; si se agota → `rate_limited` y `partial` |
| T-13 | source unavailable | 5xx o DNS → `source_unavailable`; collection `failed`; el informe lo incluye en limitaciones |
| T-14 | collection reproducibility | desde los raws guardados se reconstruyen exactamente los normalizados y observaciones de un run anterior (hash igual) |
| T-15 | absence rules | una regla de ausencia no emite findings con `not_available` / `not_supported` / `insufficient_data` |
| T-16 | measurement kind | una regla que compara `field` con `lab` sin declararlo falla la validación |
| T-17 | no network | cualquier intento de abrir un socket en tests falla |

Tests específicos de SERP en `SEARCH_INTELLIGENCE.md` §9 y de competidores en `COMPETITOR_MODEL.md` §8.
