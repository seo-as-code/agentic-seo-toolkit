# Revisión arquitectónica de la Fase 1A

> **Registro histórico.** Este documento recoge el estado **anterior** a las decisiones. Las
> decisiones finales (qué se aprobó, qué se modificó y qué se difirió) están en
> `PHASE1A_REPORT.md` y en `DECISIONS.md` (ADR-025 a ADR-032). No se ha actualizado su
> contenido a propósito: los términos `SERPItem`, `ADR-P0x` y la numeración D-3/D-4/D-6/D-7
> son los de la revisión.

> **Propósito:** decidir qué propuestas de la Fase 1A se aprueban, se modifican o se rechazan.
> **Base:** el diseño real ya escrito en los documentos de la Fase 1A (sin reinterpretarlo). Donde
> el diseño tiene huecos o erratas, se señalan aquí (§0) en lugar de corregirlos en silencio.
> **Estado:** Fase 0 cerrada (commit `5ac51c9`). Fase 1A sin commit. Ningún modelo cambiado.
> Ninguna API conectada. Ningún repositorio existente modificado.

---

## 0. Erratas y huecos detectados al preparar esta revisión (no corregidos)

| # | Documento | Problema | Propuesta |
|---|---|---|---|
| E-1 | `COLLECTOR_ARCHITECTURE.md` §4.4 | el ejemplo de `source_version` dice "Screaming Frog 21.x"; la versión verificada es la **19.8** | corregir el ejemplo al aprobar |
| E-2 | varios | la numeración de decisiones salta: existen **D-3, D-4, D-6, D-7**; **no existen D-1, D-2 ni D-5** | renumerar o dejar constancia de que no hay más decisiones |
| E-3 | `SOURCE_CAPABILITY_MATRIX.md` | **Website / HTTP** está en el inventario (A.1) pero **no tiene fila** en la matriz; el fetch HTTP solo aparece dentro del native crawler | añadir la fila si se aprueba la priorización del §10 |
| E-4 | `SOURCE_CAPABILITY_MATRIX.md` | GA4 figura como **P1** y el native crawler como **P2** (robots/sitemap P1). La lista P0 de la petición de revisión incluye Website, Native Crawler y GA4 como P0: **hay discrepancia** (ver §10) | decisión del revisor |
| E-5 | `SEARCH_INTELLIGENCE.md` | el modelo se llama `SERPItem`; en la petición de revisión se llama `SERPResult`. Son el **mismo concepto** | elegir un nombre |
| E-6 | `COLLECTOR_ARCHITECTURE.md` §9 | H-8 **no es un cambio**: confirma que `ProducerType` no cambia. Las "8 propuestas" son en rigor 7 cambios + 1 confirmación | tenerlo en cuenta al aprobar |

---

## 1. Documentos

| Documento | Estado | Para qué sirve |
|---|---|---|
| `SOURCE_INVENTORY.md` | nuevo (1A) | qué aporta cada fuente, qué preguntas responde, tipo de medición, límites, semántica de ausencia y verificación (`VERIFIED_DOCS` / `VERIFIED_LOCAL` / `VERIFICATION_REQUIRED`). Incluye A.5.1: la verificación de Screaming Frog 19.8 con los exports reales |
| `SOURCE_CAPABILITY_MATRIX.md` | nuevo (1A) | matriz Source × Capability con las 13 columnas pedidas + tabla de conceptos de search intelligence |
| `COLLECTOR_ARCHITECTURE.md` | nuevo (1A) | documento central: cadena canónica, Source frente a Capability, Collection frente a Run, idempotencia, cobertura y ausencia, tipos de medición, modelos propuestos, **H-1…H-8**, **ADR-P01…P08**, storage y plan de tests T-01…T-17 |
| `REUSE_PLAN.md` | nuevo (1A) | clasificación REUSE / ADAPTER / REFACTOR / REWRITE / DO NOT IMPORT por capacidad de los repos existentes |
| `SEARCH_INTELLIGENCE.md` | nuevo (1A) | modelo SearchQuery / QuerySet / SERP / SERPItem, features, capacidades de DataForSEO, métricas competitivas y tests S-01…S-13 |
| `COMPETITOR_MODEL.md` | nuevo (1A) | declarado frente a observado, candidatos, señales, vocabulario de clasificación y tests C-01…C-09 |
| `ROADMAP.md` | modificado (1A) | añade Fase 1A y el orden propuesto para la 1B |
| `PHASE1A_REVIEW.md` | nuevo | este informe |
| `REUSE_INVENTORY.md` | Fase 0 | inventario inicial; `REUSE_PLAN.md` lo amplía |
| `DECISIONS.md` | Fase 0 | ADR-001…024. **Las ADR-P de la 1A no están registradas aquí** (pendientes de aprobación) |
| `DATA_MODEL.md`, `ARCHITECTURE.md`, `DATA_GOVERNANCE.md`, `PHASE0_REPORT.md` | Fase 0 | referencia; sin cambios en la 1A |

Material de trabajo fuera de git: `data/sf_sample/` (3 exports reales de SF, git-ignorados; no se copió ningún valor a los documentos).

---

## 2. Las 8 propuestas de cambio sobre la Fase 0 (H-1…H-8), sin modificar

Texto literal de `COLLECTOR_ARCHITECTURE.md` §9, ampliado con el análisis pedido.

### H-1 — Renombrar la entidad `Source` → `RawArtifact`; `run_id` → `collection_id`
| Aspecto | Detalle |
|---|---|
| Problema | en el lenguaje del proyecto "Source" es el **proveedor** (GSC, SF…), pero la entidad `Source` de la Fase 0 es un **fichero raw**. Además, `Source.run_id` ata el raw a una ejecución de análisis |
| Modelo afectado | `Source`, `AuditReport.source_ids`, `Evidence.source_id`, `Metric.source_id`, `SearchPerformance.source_id`, `AnalyticsData.source_id`, `Page.source_id`, `AIVisibilityObservation.source_id`, `FilesystemRepository.ingest_file`, `ReportAssembler` |
| Solución | renombrar a `RawArtifact`, sustituir `run_id` por `collection_id`, añadir `page_index`, `media_type`, `response_hash` |
| Por qué es necesaria | sin el renombre, "Source" significa dos cosas y los documentos y el código se contradicen; sin `collection_id` no hay dónde anclar la adquisición |
| Alternativa considerada | mantener el nombre `Source` y documentar la ambigüedad (descartada por confusión permanente) |
| Impacto en la arquitectura | medio: el vocabulario cambia en todas las capas |
| Impacto en modelos | renombre en ~8 modelos que referencian `source_id` (pueden pasar a `raw_artifact_id` o quedarse como alias; **por decidir**) |
| Impacto en provenance | `Provenance.source_ids` pasaría a significar ids de raw artifacts (o se renombra) |
| Impacto en storage | `objects/Source/` → `objects/RawArtifact/` |
| Impacto en reporting | manifiesto `AuditReport.source_ids` → `raw_artifact_ids` |
| Compatibilidad con Fase 0 | **rompe** (nombres de campos y de modelos, schemas JSON) |
| ¿Antes de la 1B? | sí, si se aprueba: cuanto más código haya, más caro es |
| Riesgo de no hacerlo | ambigüedad Source/proveedor en todo el código de collectors |

### H-2 — Nueva entidad `Collection` + `CollectionStatus`, `AcquisitionOutcome`, `CoverageReport`
| Aspecto | Detalle |
|---|---|
| Problema | no hay dónde registrar qué se pidió, con qué parámetros, cómo terminó (completa, parcial, fallida) ni con qué cobertura |
| Modelo afectado | nuevo; `Run` pierde el papel de adquisición |
| Solución | `Collection` (campos en `COLLECTOR_ARCHITECTURE.md` §4.4, incluido `import_metadata` añadido tras verificar SF) + enums y `CoverageReport` (§6) |
| Por qué es necesaria | distinguir "0 resultados", "no pudimos obtenerlo" y "la fuente no lo ofrece" empieza en la adquisición |
| Alternativa considerada | meter request y cobertura dentro de `Run` o de `Source` (descartada: mezcla análisis y adquisición; un run consume varias adquisiciones) |
| Impacto en la arquitectura | alto: nueva raíz de la provenance de todo lo adquirido |
| Impacto en modelos | añade entidad + 3-4 tipos auxiliares; no rompe modelos existentes por sí sola |
| Impacto en provenance | la provenance de los datos normalizados se ancla en la collection |
| Impacto en storage | `objects/Collection/` |
| Impacto en reporting | sección de cobertura por collection; `limitations` automáticas |
| Compatibilidad con Fase 0 | aditiva (no rompe), salvo en combinación con H-1/H-3/H-7 |
| ¿Antes de la 1B? | **sí**: es el contrato base de todo collector |
| Riesgo de no hacerlo | collectors sin cobertura registrada → diagnósticos falsos por ausencia |

### H-3 — Storage: `collections/<collection_id>/raw/` en lugar de `runs/<run_id>/raw/`
| Aspecto | Detalle |
|---|---|
| Problema | el raw vive dentro de un run de análisis; no se puede reutilizar (p. ej. un crawl de SF usado en dos auditorías) |
| Modelo afectado | layout de storage (ADR-022), `ingest_file` |
| Solución | raw bajo la collection |
| Por qué es necesaria | los raws son de la adquisición, no del análisis |
| Alternativa considerada | copiar el raw a cada run (descartada: duplica datos y rompe la deduplicación por hash) |
| Impacto en la arquitectura | bajo-medio |
| Impacto en modelos | ninguno directo (salvo `raw_location`) |
| Impacto en provenance | ninguno adicional (ya cubierto por H-1/H-2) |
| Impacto en storage | cambia el layout; modifica ADR-022 |
| Impacto en reporting | ninguno |
| Compatibilidad con Fase 0 | **rompe** el layout (sin datos reales que migrar hoy) |
| ¿Antes de la 1B? | sí, junto con H-2 |
| Riesgo de no hacerlo | raws duplicados o atados al primer run que los usó |

### H-4 — `Metric` → `Observation` con `value: JsonValue | None`, `availability`, `measurement_kind`, `subject`
| Aspecto | Detalle |
|---|---|
| Problema | `Metric.value: float` no representa observaciones categóricas (404, canonical distinto, feature presente, veredicto de URL Inspection) ni la disponibilidad del dato ni el tipo de medición (campo, laboratorio…) |
| Modelo afectado | `Metric`, `Evidence.metric_id`, `Finding.metric_ids`, `AuditReport.metric_ids`, `SearchCtrAnalyzer`, `CtrOpportunityRule`, `ReportAssembler` |
| Solución | `Observation` con `subject`, `property`, `value: JsonValue | None`, `unit?`, `availability`, `measurement_kind`, `period` u `observed_at`, `dimensions`, `collection_ids`, `provenance`. `value is None` ⇔ `availability ∉ {observed, zero_value}` |
| Por qué es necesaria | sin disponibilidad, un "no hay dato" acaba como 0; sin `measurement_kind`, se mezclan campo y laboratorio |
| Alternativas consideradas | (a) ampliar `Metric` sin renombrarla; (b) `CrawlObservation`, `LogObservation`, `PerformanceObservation` como modelos separados (descartada: misma forma, duplicación) |
| Impacto en la arquitectura | alto: es el modelo de mayor volumen del sistema |
| Impacto en modelos | rompe `Metric` y sus referencias |
| Impacto en provenance | igual que `Metric` hoy (compuesta desde lo normalizado) + `collection_ids` |
| Impacto en storage | el mayor volumen → requiere H-/ADR-P08 (Parquet) para escalar |
| Impacto en reporting | las tablas muestran la disponibilidad ("0", "sin datos", "no disponible") |
| Compatibilidad con Fase 0 | **rompe** (vertical slice, tests, schemas) |
| ¿Antes de la 1B? | sí, si se aprueba: todo collector y normalizer produce observaciones |
| Riesgo de no hacerlo | diagnósticos falsos por ausencia; mezcla de campo y laboratorio |

### H-5 — `Provenance`: + `collection_ids`; `run_id` opcional solo para objetos de adquisición
| Aspecto | Detalle |
|---|---|
| Problema | OI-003: `Provenance.run_id` singular impide objetos derivados de adquisiciones de distintos momentos y fuentes |
| Modelo afectado | `Provenance`, `compose_provenance`, `ReportAssembler` (comprobación de runs) |
| Solución | `collection_ids: list[str]`; `run_id` obligatorio en objetos de análisis y opcional en objetos de adquisición |
| Por qué es necesaria | ver §9 (OI-003) |
| Alternativa considerada | ver §9 (4 alternativas) |
| Impacto en la arquitectura | medio |
| Impacto en modelos | todos los que embeben `Provenance` (no cambia su forma, añade un campo) |
| Impacto en provenance | central |
| Impacto en storage | ninguno |
| Impacto en reporting | la comprobación de runs del assembler pasa a considerar collections |
| Compatibilidad con Fase 0 | **rompe parcialmente** (`run_id` pasa a opcional; los validadores cambian) |
| ¿Antes de la 1B? | sí, si se aprueba H-2 |
| Riesgo de no hacerlo | cualquier comparación de periodos o fuentes choca con `compose_provenance` |

### H-6 — `SourceType`: + `jetoctopus`, `uberall`, `pagespeed_insights`, `lighthouse`, `url_inspection`, `google_business_profile`, `crux_history`
| Aspecto | Detalle |
|---|---|
| Problema | el enum cerrado no cubre las fuentes del inventario |
| Modelo afectado | `models.enums.SourceType` |
| Solución | añadir valores (ADR al ser taxonomía cerrada) |
| Por qué es necesaria | sin ello no se puede etiquetar el raw de esas fuentes |
| Alternativa considerada | sustituir el enum por el catálogo `sources.yaml` (ADR-P03). **Pendiente**: si el enum se mantiene como espejo del catálogo o se retira |
| Impacto en la arquitectura | bajo |
| Impacto en modelos | aditivo |
| Impacto en provenance | ninguno |
| Impacto en storage | ninguno |
| Impacto en reporting | ninguno |
| Compatibilidad con Fase 0 | compatible (aditivo) |
| ¿Antes de la 1B? | solo antes del collector de cada fuente nueva |
| Riesgo de no hacerlo | bajo |

### H-7 — `Run`: + `consumed_collection_ids[]`; semántica "solo análisis"
| Aspecto | Detalle |
|---|---|
| Problema | `Run` mezcla adquisición y análisis |
| Modelo afectado | `Run`, vertical slice |
| Solución | `Run` = ejecución de análisis que declara las collections que consume |
| Por qué es necesaria | un análisis combina adquisiciones de fuentes y fechas distintas |
| Alternativa considerada | `Run` como contenedor de collections (1:N, descartado: impide reutilizarlas entre runs) |
| Impacto en la arquitectura | medio |
| Impacto en modelos | aditivo en campos; **cambia el significado** de `Run` |
| Impacto en provenance | los objetos de análisis se trazan a `run_id` + `collection_ids` |
| Impacto en storage | `runs/<run_id>/` conserva solo `state.json` |
| Impacto en reporting | el manifiesto sigue fijando `run_ids` |
| Compatibilidad con Fase 0 | compatible en forma, **no en semántica** |
| ¿Antes de la 1B? | sí, con H-2 |
| Riesgo de no hacerlo | ambigüedad sobre qué es un run |

### H-8 — `ProducerType`: sin cambios
| Aspecto | Detalle |
|---|---|
| Contenido | **no es un cambio**: confirma que los collectors siguen siendo `collector` y que una importación de export es `collector` con `Collection.mode = import_export` |
| Compatibilidad | total |
| Qué hay que aprobar | solo confirmar que no hace falta un valor `importer` |

---

## 3. Las 8 decisiones arquitectónicas (ADR-P01…P08)

| ADR | Decisión | Contexto | Alternativas | Recomendada | Consecuencias | ¿Requiere ADR? | ¿Afecta a Fase 0? | ¿Solo Fase 1? |
|---|---|---|---|---|---|---|---|---|
| P01 | Collection como entidad separada de Run | Run mezcla adquisición y análisis; los raws no se pueden reutilizar | (a) Collection dentro de Run 1:N; (b) request y cobertura en `Source` | Collection independiente; Run N:M Collection | nueva raíz de provenance; H-2, H-3, H-7 | sí | **sí** | no |
| P02 | Resolver OI-003 con `collection_ids` en provenance | `Provenance.run_id` singular | ver §9 | `collection_ids` + `run_id` opcional en adquisición (**la decisión queda abierta**) | cambia `compose_provenance` y el assembler | sí | **sí** | no |
| P03 | Catálogos estáticos de sources y capabilities | Source ≠ Capability, relación N:M | (a) entidades en storage; (b) solo el enum `SourceType` | YAML versionado, como `finding_codes.yaml` | nuevo `catalog/`; relación con `SourceType` por decidir | sí | parcialmente (enum) | mayormente |
| P04 | Semántica de ausencia: `CollectionStatus` + `AcquisitionOutcome` + `DataAvailability` + reglas de uso (5 reglas, la 5ª añadida tras SF) | evitar diagnósticos falsos por "no hay datos" | (a) usar `None`/0; (b) un único enum de estado | tres niveles separados (adquisición, intento, dato) | toda regla de ausencia consulta la cobertura | sí | **sí** (vía H-4) | no |
| P05 | `Observation` sustituye a `Metric`, con `measurement_kind` obligatorio | `Metric` solo float; campo y laboratorio mezclables | ampliar `Metric`; modelos por tipo | `Observation` única + catálogo de propiedades | rompe `Metric` | sí | **sí** | no |
| P06 | Modelo SERP: `SearchQuery`, `QuerySet`, `SERP`, `SERPItem`; features como tipos, no entidades | SERP ≠ keyword + posición | `SERPFeature` como entidad; SERP como observación plana | 4 entidades + catálogo de features + observaciones derivadas | storage de volumen (P08) | sí | no | **sí** |
| P07 | Competidores declarados frente a observados; nunca clasificación automática | un dominio que aparece no es un competidor | modelo único `Competitor`; clasificación automática | `DeclaredCompetitor` + `CompetitorCandidate` + observaciones | revisión humana obligatoria | sí | no | **sí** |
| P08 | Storage en columnas (Parquet) para `Observation`, `SERPItem` y `SearchPerformance` antes de adquirir a escala | un JSONL por entidad no escala | seguir con JSONL; SQLite | Parquet + DuckDB para volumen; JSONL con revisiones para entidades de control | **añade dependencias** (pyarrow/duckdb: por decidir) | sí | **sí** (ADR-009/022) | no |

---

## 4. Modelos nuevos propuestos

| Modelo | Tipo | Propósito | Por qué no encaja en uno existente | Relaciones | Lifecycle | Provenance | Evidence | Storage | Reporting | ¿Persistir? |
|---|---|---|---|---|---|---|---|---|---|---|
| **Collection** | entidad | registrar una adquisición (request, cobertura, intentos, coste, `import_metadata`) | `Run` es análisis; `Source` es un fichero | Project 1:N; 1:N RawArtifact; N:M Run | revisiones `running → complete/partial/failed`; `duplicate_of` | raíz de lo adquirido | aparece en la cadena; alimenta limitaciones | `objects/Collection/` (JSONL) | sección de cobertura | **sí** |
| **RawArtifact** | entidad | fichero o respuesta original con hash | es la actual `Source` renombrada (H-1) | N:1 Collection | inmutable | con collector step | origen de toda la evidencia | raw en `collections/<id>/raw/` + objeto JSONL | no directo | **sí** |
| **Observation** | entidad | hecho observado o calculado con disponibilidad y tipo de medición | `Metric` solo admite float | cita collections y provenance; citada por `Evidence` | inmutable | compuesta | `Evidence.observation_id` | **volumen** → Parquet (P08) | tablas con disponibilidad | **sí** |
| **SearchQuery** | entidad | texto normalizado + idioma; etiquetas de intención con provenance | no existe; el `Query` del Lab no se importa (ADR-008) | N:M QuerySet; 1:N SERP | inmutable (las etiquetas se añaden) | origen (`gsc`, `manual`…) | etiquetas con fuente | JSONL (bajo volumen) o Parquet | por query | **sí** |
| **QuerySet** | entidad | conjunto versionado con propósito y contextos | no existe | N:M SearchQuery; lo fija la collection (`id@rev`) | revisiones | `build_provenance` | define el denominador de las métricas competitivas | JSONL | contexto del informe | **sí** |
| **SERP** | entidad | instantánea query × contexto × momento | no existe | N:1 SearchQuery, N:1 Collection, 1:N SERPItem | inmutable | desde el raw | contexto de toda observación competitiva | Parquet | por query y contexto | **sí** |
| **SERPItem** (= "SERPResult") | entidad | cada elemento con tipo, ranks, URL, dominio, snippet, anidamiento y locator | no existe | N:1 SERP; `parent_item_id` | inmutable | desde el raw (`raw_locator`) | citado por observaciones de presencia | **volumen** → Parquet | derivados | **sí** |
| **SERPFeature** | **no es modelo** | tipo canónico (catálogo) + observaciones de presencia y propiedad | se deriva de `SERPItem.feature_type` | — | — | — | vía `Observation` | catálogo YAML | tablas de features | **no** (concepto derivado) |
| **DeclaredCompetitor** | entidad | competidor afirmado por el cliente | no existe; es una afirmación humana, no un dato | Project; opcional `Entity` | revisiones (`active/retired`) | quién y dónde lo declaró | afirmación, no evidencia | JSONL | cruce con observados | **sí** |
| **CompetitorCandidate** | entidad | dominio o entidad que supera umbrales en un query set | no existe | QuerySet@rev, collections, run, observaciones | revisiones (`candidate → confirmed/rejected/needs_review`) | regla, parámetros | `observation_ids` | JSONL | lista de candidatos con estado | **sí** |
| **Competitor** (genérico) | **no propuesto** | — | se desdobla en los dos anteriores a propósito | — | — | — | — | — | — | **no** |
| **CompetitorObservation** | **no es modelo** | presencia, overlap y posiciones de un dominio | es una `Observation` con `subject.kind = domain` | — | — | — | — | Parquet (como Observation) | — | **no** (derivado) |
| **CrawlObservation**, **LogObservation**, **PerformanceObservation** | **no son modelos** | — | misma forma que `Observation`; la diferencia es `measurement_kind` | — | — | — | — | — | — | **no** |
| **CrawlResource** | entidad (**por decidir, D-3**) | cualquier URL descubierta en un crawl (HTML, JS, imagen, PDF, redirección) | `Page` es solo el snapshot on-page de un HTML | Collection; `Page` como vista | inmutable | crawl | status, indexabilidad (SF) | Parquet | inventario técnico | **probablemente sí** (D-3) |
| **LinkEdge** | entidad (por decidir) | arista del grafo de enlaces | no existe | origen/destino CrawlResource | inmutable | crawl | enlaces rotos, huérfanas | Parquet (alto volumen) | grafo | **probablemente sí** (en cuanto se importe el grafo) |
| **Listing** | entidad (**por decidir, D-4**) | ficha de un directorio (NAP, categorías, sync) | no existe | Entity, Project | revisiones (estado de sync) | GBP/Uberall/Business Data | consistencia NAP | JSONL | local | por decidir |
| `CollectionStatus`, `AcquisitionOutcome`, `DataAvailability`, `measurement_kind` | enums | semántica de ausencia y tipo de medición | no existen | — | — | — | — | — | — | como enums |
| `CoverageReport`, `CollectionAttempt`, `import_metadata` | value objects | dentro de `Collection` | — | — | — | — | — | embebidos | — | embebidos |
| `SourceDescriptor`, `Capability` | catálogo YAML | describir fuentes y capacidades | no son datos de proyecto | N:M | versionado con el código | — | — | `catalog/*.yaml` | — | **no** en storage |

---

## 5. SERP y search intelligence

```text
Project
 → QuerySet (versionado; propósito; contextos: motor, se_domain, país, ubicación, idioma, dispositivo, OS)
   → SearchQuery (id = hash(texto normalizado + idioma); etiquetas de intención con fuente)
     → Collection (fuente = DataForSEO, capability = serp.snapshot, request = query_set@rev + contexto; cobertura)
       → SERP (instantánea normalizada de UNA respuesta)
         → SERPItem (cada elemento; ranks; anidamiento)
           → SERPFeature (tipo canónico del item + observaciones de presencia y propiedad)
             → Domain / Entity (registrable domain vía PSL; entity_id opcional)
               → Observation competitiva (presencia, overlap, gap, distribución, propiedad de features)
```

**Qué se conserva de una SERP** (no se reduce a keyword + posición):

| Grupo | Campos |
|---|---|
| identidad y contexto | `query_id`, `query_set_id@rev`, `search_engine`, `se_domain`, ubicación **pedida y devuelta**, `language`, `device`, `os`, `observed_at` (≠ `requested_at`) |
| adquisición | `collection_id`, `raw_artifact_id`, `check_url` (para reproducirla a mano) |
| cobertura | `depth_requested`, `pages_count`, `items_count`, `se_results_count`, `availability` |
| composición | `item_types[]`, `ai_overview_status` (`not_requested` / `absent` / `present`), `refinement_chips` |
| calidad de la muestra | `spell` (autocorrección: la SERP puede no ser de la query pedida) |
| por item | `item_type_raw`, `feature_type`, `rank_absolute`, `rank_group`, `page`, `url`, `domain`, `registrable_domain`, `title`, `snippet` (+ pre/extended), `breadcrumb`, `website_name`, `flags` (`checks`), `rich` (rating, price, sitelinks, images), `parent_item_id`, `external_ids`, `raw_locator`, `pixel_rect` opcional |

**Reglas clave:**
- la posición de GSC (media) y el rank de la SERP (una muestra) no se mezclan;
- varios items del mismo dominio se conservan todos;
- una feature no pedida es `not_available`, no ausente;
- DataForSEO Labs es `third_party_estimate`, no una observación.

---

## 6. Competidores

| | Declared Competitor | Observed Search Competitor (`CompetitorCandidate`) |
|---|---|---|
| Origen | cliente o proyecto | SERPs de un query set |
| Naturaleza | afirmación | observación calculada |
| Alcance | negocio | query set@rev × contextos × ventana de collections |
| Estado | `active` / `retired` | `candidate → confirmed / rejected / needs_review` (humano) |

**Cómo se evita declarar competidor a un dominio que aparece una vez** (`COMPETITOR_MODEL.md` §3):
1. umbral doble desde config: ≥ X % de queries del set **y** ≥ K queries absolutas;
2. el denominador son solo las SERPs `complete`; las parciales y fallidas se cuentan aparte;
3. el propio dominio del cliente se excluye (`self`);
4. los resultados se calculan **por contexto** (dispositivo, ubicación);
5. el candidato nunca se confirma ni se clasifica solo: revisión humana con evidencia;
6. los competidores "según el proveedor" (Labs) se guardan como estimación y no crean candidatos.

**Señales para después** (ninguna clasifica sola):
- frecuencia y overlap de queries (SERPItems);
- intención (etiquetas con fuente);
- posición (mejor rank y distribución);
- features poseídas;
- entidad (`Entity` + evidencia web);
- categoría (Labs `categories_for_domain`, `VERIFICATION_REQUIRED`, o humano);
- relación con el negocio (humano);
- tipo de dominio (humano o regla futura con evidencia).

Vocabulario: `direct_competitor`, `indirect_competitor`, `marketplace`, `aggregator`,
`directory`, `informational_source`, `other_serp_participant`, `self`, `unknown`.
**Sin algoritmo implementado.**

---

## 7. Screaming Frog 19.8: verificación

**Material:**
- 3 exports reales *Internal → All* de SF **19.8, versión gratuita** (la última es la 24.3): 2 con la interfaz en español (dos secciones del sitio) y 1 en inglés (misma sección que uno de los españoles: 194/194 URLs en común);
- análisis solo estructural;
- detalle en `SOURCE_INVENTORY.md` A.5.1.

### 7.1 Las 63 columnas verificadas (mismo orden en ES y EN)

| # | ES | EN | # | ES | EN |
|---|---|---|---|---|---|
| 0 | Dirección | Address | 32 | Número de oraciones | Sentence Count |
| 1 | Tipo de contenido | Content Type | 33 | Media de palabras por oración | Average Words Per Sentence |
| 2 | Código de respuesta | Status Code | 34 | Puntuación de facilidad de lectura de Flesch | Flesch Reading Ease Score |
| 3 | Respuesta | Status | 35 | Lectura | Readability |
| 4 | Indexabilidad | Indexability | 36 | Proporción de texto | Text Ratio |
| 5 | Estado de indexabilidad | Indexability Status | 37 | Nivel de profundidad | Crawl Depth |
| 6 | Título 1 | Title 1 | 38 | Profundidad de carpeta | Folder Depth |
| 7 | Longitud del título 1 | Title 1 Length | 39 | Link Score | Link Score |
| 8 | Ancho de píxeles del título 1 | Title 1 Pixel Width | 40 | Enlaces internos | Inlinks |
| 9 | Meta description 1 | Meta Description 1 | 41 | Enlaces internos únicos | Unique Inlinks |
| 10 | Longitud de la meta description 1 | Meta Description 1 Length | 42 | Enlaces JS únicos | Unique JS Inlinks |
| 11 | Ancho de píxeles de la meta description 1 | Meta Description 1 Pixel Width | 43 | % del total | % of Total |
| 12 | Meta Keywords 1 | Meta Keywords 1 | 44 | Enlaces salientes | Outlinks |
| 13 | Longitud de meta keywords 1 | Meta Keywords 1 Length | 45 | Enlaces salientes únicos | Unique Outlinks |
| 14 | H1-1 | H1-1 | 46 | Enlaces salientes JS únicos | Unique JS Outlinks |
| 15 | Longitud de H1-1 | H1-1 Length | 47 | Enlaces salientes externos | External Outlinks |
| 16 | H2-1 | H2-1 | 48 | Enlaces salientes externos únicos | Unique External Outlinks |
| 17 | Longitud de H2-1 | H2-1 Length | 49 | Enlaces salientes JS externos únicos | Unique External JS Outlinks |
| 18 | H2-2 | H2-2 | 50 | Coincidencia de similitud más cercana | Closest Similarity Match |
| 19 | Longitud de H2-2 | H2-2 Length | 51 | Semiduplicados (N.º) | No. Near Duplicates |
| 20 | Meta robots 1 | Meta Robots 1 | 52 | Errores ortográficos | Spelling Errors |
| 21 | X-Robots-Tag 1 | X-Robots-Tag 1 | 53 | Errores gramaticales | Grammar Errors |
| 22 | Meta Refresh 1 | Meta Refresh 1 | 54 | Hash | Hash |
| 23 | Elemento de enlace canónico 1 | Canonical Link Element 1 | 55 | Tiempo de respuesta | Response Time |
| 24 | rel="next" 1 | rel="next" 1 | 56 | Last Modified | Last Modified |
| 25 | rel="prev" 1 | rel="prev" 1 | 57 | URL de redirección | Redirect URL |
| 26 | HTTP rel="next" 1 | HTTP rel="next" 1 | 58 | Tipo de redirección | Redirect Type |
| 27 | HTTP rel="prev" 1 | HTTP rel="prev" 1 | 59 | Cookies | Cookies |
| 28 | Elemento de enlace amphtml | amphtml Link Element | 60 | Versión HTTP | HTTP Version |
| 29 | Tamaño (bytes) | Size (bytes) | 61 | Dirección codificada de URL | URL Encoded Address |
| 30 | Transferido (bytes) | Transferred (bytes) | 62 | Marca temporal del rastreo | Crawl Timestamp |
| 31 | Recuento de palabras | Word Count | | | |

### 7.2 Problemas: fuente → problema → riesgo → tratamiento propuesto

| # | Fuente | Problema | Riesgo | Tratamiento propuesto (en el nuevo toolkit) |
|---|---|---|---|---|
| SF-1 | export CSV | UTF-8 **con BOM** | la primera cabecera no coincide ("﻿Dirección") | leer con `utf-8-sig` |
| SF-2 | columnas decimales (33, 34, 36, 43, 55) | **coma decimal con interfaz ES, punto con EN** (misma máquina); los valores son idénticos tras normalizar | parseo erróneo (`0,123` como texto o como 123) | parseo por columna según `ui_language` declarado; `HTTP Version` como texto |
| SF-3 | `Crawl Timestamp` | fecha **sin zona horaria** | UTC incorrecto; los modelos rechazan fechas sin zona | la collection declara `data_timezone`; sin ella, el import falla |
| SF-4 | `Last Modified` | cabecera HTTP literal; vacía si el servidor no la envía | tomar el vacío por un error | parsear la fecha HTTP; vacío → `no_data` |
| SF-5 | `Hash` | MD5 **sin ceros a la izquierda** (31 y 30 caracteres) | comparaciones falsas | rellenar a 32 |
| SF-6 | `Indexability`, `Indexability Status`, `Readability` | **valores traducidos** (`No indexable`↔`Non-Indexable`, `Error de cliente`↔`Client Error`, bandas de legibilidad); `Status` en inglés en ambos idiomas | reglas que solo reconocen un idioma | mapeo de valores por idioma → enums canónicos; `Muy difícil`↔`Very Hard` pendiente de ver |
| SF-7 | Link Score, near duplicates, ortografía y gramática | columnas **100 % vacías** porque la función está inactiva o no se ejecutó (probable efecto de la versión gratuita) | tomar "desactivado" por "no hay problemas" | la collection guarda la config y la licencia; esas columnas → `not_available` |
| SF-8 | directivas (meta robots, X-Robots, refresh, rel next/prev, amphtml) | vacío = etiqueta ausente | ninguno si se interpreta bien | vacío con crawl completo → `observed` "sin directiva" |
| SF-9 | columnas de longitud | 0 con texto vacío | doble contabilidad | recalcular desde el texto; no observación independiente |
| SF-10 | cabecera | el conjunto de columnas **varía** con los datos o la config (no hay `H1-2`; sí `H2-2`) | el normalizer rompe o pierde datos en silencio | columnas requeridas frente a opcionales + `header_fingerprint` |
| SF-11 | fichero | el export **no se describe a sí mismo** (tipo, versión, idioma, zona, licencia); el nombre del fichero no es fiable (uno de los exports se llama `…csv..csv`) | import mal etiquetado | `import_metadata` obligatorio en la collection |
| SF-12 | filas | incluye recursos no HTML (JavaScript) | tratarlos como páginas | `CrawlResource` para todo; `Page` solo para HTML |
| SF-13 | `Response Time`, `Transferred (bytes)`, `Hash`, `Crawl Timestamp` | **volátiles entre crawls** (hash distinto en 191/194 URLs: el HTML cambia entre peticiones) | detectar "cambios" falsos; tomar un tiempo puntual por una métrica estable | no usar el hash de SF para detectar cambios; tiempos como muestra puntual; `duplicate_of` no aplica a crawls |
| SF-14 | `scripts/sf/sf_utils.py` (repo existente) | **4 nombres EN incorrectos**: `Response` (real `Status`), `Near Duplicates` (real `No. Near Duplicates`), `Size (Bytes)` (real `Size (bytes)`), `Transferred (Bytes)` (real `Transferred (bytes)`); además falta `H1-2` y cubre solo 29 de 63 columnas | el código actual pierde columnas en silencio | **no se modifica `sf_utils.py`**; el toolkit usa su propio mapeo verificado |
| SF-15 | versión | 19.8 frente a la 24.3 actual (5 versiones mayores) | columnas distintas en otras versiones | el mapeo vale **solo para 19.8**; otras versiones → `VERIFICATION_REQUIRED` hasta contrastarlas |
| SF-16 | licencia | versión gratuita (límite de URLs y funciones) | exports incompletos sin aviso | `tool_license` en `import_metadata`; `limitations` en el informe |

Sin verificar todavía: exports de enlaces (grafo), redirect chains, hreflang, structured
data, images; la unidad de `Response Time`; la licencia de pago.

---

## 8. Reutilización (resultado final)

Nota general: **ningún script existente se puede importar sin efectos secundarios** (rutas del
repo padre, credenciales en rutas fijas, `print`, pandas). Incluso ADAPTER significa "envolver
la lógica equivalente", no importar entre repos.

| Repo | Capacidad | Clasificación | Por qué |
|---|---|---|---|
| SEO-as-Code | GSC Search Analytics (`gsc_fetch.py`) | **REWRITE** | se ejecuta al importarse (`sys.exit`); dimensiones y fechas fijas; sin `date`, `country`, `device` ni `dataState`. Solo sirve el patrón de paginación |
| SEO-as-Code | GSC OAuth (`gsc_oauth.py`) | **REWRITE** | token en pickle; rutas fijas |
| SEO-as-Code | GSC análisis (`gsc_analyze_enterprise.py`) | **REWRITE** | los cálculos pasan a analyzers |
| SEO-as-Code | GA4 (`ga4_extract.py`) | **REFACTOR** | `limit = 100000` sin paginación (truncado silencioso); property ID de un cliente escrito en el código |
| SEO-as-Code | GA4 utilidades (`normalize_channel`, `build_page_url`) | **REFACTOR** | útiles para el normalizer |
| SEO-as-Code | CrUX (`crux_analyze_enterprise.py`) | **REFACTOR** | solo origin, sin form factor ni `insufficient_data`; umbrales en el código (→ regla) |
| SEO-as-Code | Screaming Frog (`sf_utils.py`) | **REFACTOR** (extraer mapeo) | la tabla ES→EN es valiosa pero incompleta y con 4 errores (SF-14) |
| SEO-as-Code | SF top issues | **DO NOT IMPORT** | específico de un cliente |
| SEO-as-Code | orquestador (`maestro_*`) | **REWRITE** | subprocess secuencial; solo referencia |
| parent-workspace-index (extra) | URL Inspection, sitemaps (`gsc_client.py`) | **ADAPTER** | funciones puras que reciben `service`; la más madura |
| parent-workspace-index | auth | **REFACTOR** | service account/OAuth con token JSON: base del proveedor de credenciales |
| parent-workspace-index | auditoría en vivo (`live_auditor.py`) | **REFACTOR** | base del fetcher HTTP; sin robots.txt ni límite de frecuencia |
| parent-workspace-index | clasificador de no indexación | **REFACTOR** | → reglas `INDEX.*` |
| AI-SEO-Toolkit | crawling (`common.py`) | **REWRITE** | sin robots.txt ni límite de frecuencia; `is_same_domain` frágil |
| AI-SEO-Toolkit | technical audit (`07`) | **REWRITE** | segundo mapeo de columnas de SF (solapamiento) |
| AI-SEO-Toolkit | entity extraction (`02`) | **DO NOT IMPORT** | regex de palabras capitalizadas: no es extracción de entidades |
| AI-SEO-Toolkit | intent (`03`) | **REWRITE** | regex; si no coincide nada devuelve `mixed` (confunde "sin datos" con una etiqueta) |
| AI-SEO-Toolkit | competitor analysis (`09`) | **DO NOT IMPORT** | compara bolsas de palabras de la home de competidores declarados; no usa SERPs |
| AI-SEO-Toolkit | cliente OpenAI y prompts | **DO NOT IMPORT** (Fase 5) | LLM fuera de alcance |
| AI-SEO-Toolkit | informes (`10`, `11`) | **REWRITE** | plantillas de referencia |
| programmatic-SEO | planner (reglas) | **REFACTOR** | deterministas (encajan con `rules/`), pero `avg_position` sin ponderar por impresiones |
| programmatic-SEO | specs de páginas | **REUSE** (referencia) | modelo de recomendación "crear página" (Fase 6) |
| geo-visibility-toolkit | esquema de prompts (`prompts.yaml`) | **REUSE** (solo esquema) | miembros de un `QuerySet` de prompts; el contenido es de un cliente |
| geo-visibility-toolkit | GEO measurement: run log + scoreboard | **ADAPTER** + **REFACTOR** | normalizer run log → `AIVisibilityObservation`; scoreboard → analyzer |
| geo-visibility-toolkit | duplicados de prompts | **REFACTOR** | validador de `QuerySet` |
| geo-visibility-toolkit | crawl de inventario, informes ODS | **DO NOT IMPORT** | específicos de un cliente |
| Inteligencia de mercado | registro de medición | **ADAPTER** | normalizer CSV → `AIVisibilityObservation` |
| Inteligencia de mercado | plantillas de proyecto y consultas | **REUSE** (referencia) | configuración |
| AI Search Diagnostic Lab | código y modelos | **DO NOT IMPORT** | ADR-008 y ADR-015 |
| AI Search Diagnostic Lab | vocabulario y metodología | **REUSE** | `EvidenceAnnotation`, necesidad → query → evidencia |
| (ninguno) | SERP / search / DataForSEO | **NEW** | no existe ninguna implementación previa |

Solapamientos a resolver:
1. mapeo de columnas de SF en 3 sitios;
2. crawling ligero en 2 sitios;
3. registro de observaciones de IA en 2 formatos;
4. autenticación de Google en 3 sitios.

---

## 9. OI-003 (`Provenance.run_id`) a la luz de la Fase 1A (sin resolver)

**Conclusión del análisis:** el modelo actual **no es suficiente**. La combinación de varias
fuentes y varios momentos es la **norma**, no la excepción.

| Fuente | Por qué choca con `run_id` único |
|---|---|
| GSC | comparaciones de periodos = dos adquisiciones; paginación = varios raws; datos que se recalculan (`first_incomplete_date`) |
| GA4 | igual que GSC; ventanas distintas de las de GSC en el mismo análisis |
| CrUX | ventana móvil de 28 días que cambia a diario; varios form factors; el histórico son otras collections |
| PSI | cada medición es una muestra; campo y laboratorio en el mismo raw |
| Screaming Frog | el crawl se ejecuta fuera del toolkit y se **reutiliza** en varias auditorías |
| DataForSEO | cientos de tareas por collection; colecciones repetidas para medir volatilidad |
| JetOctopus | crawls programados por el proveedor; logs como ventana continua |
| Uberall | instantáneas de estado de sincronización en el tiempo |
| GEO | repeticiones por prompt × motor × fecha; varios motores en el mismo análisis |

**Alternativas (decisión abierta):**

| Alt. | Descripción | Pros | Contras |
|---|---|---|---|
| A | `Collection` + `Provenance.collection_ids`; `run_id` opcional en objetos de adquisición (propuesta H-5 / ADR-P02) | separa adquisición de análisis; los raws se reutilizan; un análisis = un run | cambia `Provenance` y los validadores; exige H-2 |
| B | `Provenance.run_ids: list[str]` (multi-run directo) | cambio mínimo | mantiene la mezcla adquisición/análisis; no registra la cobertura |
| C | tipo de provenance para agregados (`DerivedProvenance` con una lista de provenances de entrada) | expresivo para comparaciones | más complejo; duplica provenance en objetos de volumen |
| D | mantener `run_id` único y copiar (re-ingestar) los raws en cada run | sin cambios de modelo | duplica datos; rompe la deduplicación por hash; falsea "cuándo se obtuvo" |

---

## 10. Priorización P0/P1/P2 resultante de la Fase 1A

**Priorización tal como está en `SOURCE_CAPABILITY_MATRIX.md`** (sin cambios):

| Fuente / capability | Prioridad en la matriz | Prioridad pedida en esta revisión | ¿Coincide? |
|---|---|---|---|
| Website / HTTP | sin fila propia (E-3); el fetch va dentro del native crawler | P0 | **no** |
| Native crawler | **P2**; robots.txt y sitemap **P1** | P0 | **no** |
| GSC Search Analytics (API) | **P0** | P0 | sí |
| GSC export CSV / sitemaps | P1 | — | — |
| GA4 | **P1** | P0 | **no** |
| Screaming Frog (Internal → All) | **P0**; grafo P1; hreflang, structured data e images P2 | P0 | sí |
| CrUX | **P0**; History P2 | P0 | sí |
| PageSpeed Insights | P1 | P1 | sí |
| Lighthouse | P2 | P1 candidato | **no** |
| URL Inspection | P1 | P1 | sí |
| DataForSEO SERP | P1; Keywords P2; Labs, Business y AI P3 | P1 | sí (SERP) |
| Web Search | P2 | P1 candidato | **no** |
| JetOctopus | P2 (si el cliente lo tiene) | P1 candidato | **no** |
| Google Business Profile | P2 | Local / Hospitality | por decidir |
| Uberall | P2 (si el cliente lo usa) | Local / Hospitality | por decidir |
| GEO Gauntlet (run log) | P1 | — | — |

**Justificación de la priorización actual:**
- **P0** = fuentes con código previo, coste bajo o nulo y evidencia central para el primer bloque de reglas técnicas y de rendimiento (GSC, SF, CrUX).
- **GA4 en P1:** requiere refactor (paginación, credenciales) y su dato de comportamiento no alimenta las primeras reglas.
- **Native crawler en P2:** Screaming Frog ya cubre el crawling. robots.txt y sitemap sí van en P1 porque son baratos y necesarios para la semántica de ausencia (URLs declaradas frente a enlazadas).
- **Lighthouse en P2:** PSI ya da laboratorio y campo sin instalar Node.
- **JetOctopus, Web Search, GBP y Uberall en P2:** dependen de contratos o accesos del cliente.

**Modificaciones posibles (sin aplicar; decisión del revisor):**
- subir Website/HTTP + native crawler a P0 como **fuente mínima sin licencias** (útil si no hay SF de pago: la versión gratuita limita URLs);
- subir GA4 a P0 si el primer entregable necesita datos de conversión y comportamiento;
- si los clientes objetivo son de **hostelería o local**, subir GBP (y Uberall si se usa) a P1.

---

## 11. Riesgos arquitectónicos

| Riesgo | Descripción | Mitigación diseñada |
|---|---|---|
| Duplicación de fuentes | la misma capability desde varias fuentes (crawling: SF, JetOctopus, nativo; GSC dentro de SF o JetOctopus) | catálogo Source × Capability; las integraciones embebidas (GSC dentro de SF) no se importan como SF |
| Datos incompatibles | posición media GSC frente a rank de SERP; volumen de Ads frente a impresiones GSC | `measurement_kind` obligatorio; prohibido comparar sin declararlo |
| Cambios de APIs | GSC, DataForSEO, GBP y Uberall versionan; SF cambia columnas entre versiones | `source_version`, `header_fingerprint`, normalizers versionados, fixtures grabados |
| Pérdida de contexto SERP | reducir la SERP a keyword + posición | modelo SERP completo (§5); raw conservado |
| Competidores mal identificados | un dominio que aparece una vez; marketplaces y medios | umbrales dobles, denominador de SERPs completas, revisión humana, sin clasificación automática |
| Datos incompletos | paginación cortada, top rows de GSC, cuotas, truncados | `CollectionStatus`, `CoverageReport`, `DataAvailability` y 5 reglas de ausencia |
| Diferencias de idioma | exports de SF traducidos (cabeceras, valores, decimales); queries con tildes | `ui_language` en `import_metadata`; normalización NFC sin quitar tildes |
| Diferencias de localización | SERPs por ubicación y dispositivo; GSC por país (alfa-3) | contexto completo en SERP; métricas por contexto |
| Laboratorio frente a campo | PSI mezcla ambos en un raw | dos familias de observaciones; `measurement_kind` |
| Provenance | OI-003 abierto | §9 |
| Idempotencia | reintentos, paginación, colecciones repetidas, respuestas con campos volátiles | `request_fingerprint`, `response_hash` sin volátiles, `duplicate_of`, raws nunca sobrescritos |
| Escalabilidad | 10⁵–10⁷ filas GSC, 10⁵ SERPItems/mes, 10⁵–10⁷ aristas | ADR-P08 (Parquet + DuckDB) antes de adquirir a escala |
| Storage | JSONL por entidad (Fase 0) | separar entidades de control (JSONL) de entidades de volumen (Parquet) |
| Credenciales | rutas con secretos en el repo padre | proveedor de credenciales inyectable; `credential_alias` |
| Datos de cliente | run logs y deliverables con nombres de cliente | fixtures sintéticos; solo estructura en docs |
| Coste | DataForSEO por SERP, profundidad y frecuencia | cobro registrado en `Collection.cost`; query sets acotados |
| Versión gratuita de SF | límite de URLs y funciones desactivadas | `tool_license` + limitaciones en el informe |

---

## 12. No cambiar todavía

Congelado hasta decidir sobre este informe:

- todos los modelos de la Fase 0 (`Source`, `Metric`, `Run`, `Provenance`, `Evidence`, `AuditReport`…) y sus validadores;
- `Provenance.run_id` (OI-003 abierto);
- el layout de storage (ADR-022) y `FilesystemRepository`;
- los enums cerrados (`SourceType`, `ProducerType`, `ConfidenceMethod`…);
- el vertical slice y sus tests;
- los 6 contratos de import-linter;
- `DECISIONS.md` (las ADR-P no se registran hasta aprobarse);
- la especificación del repo padre (`parent-workspace/docs/specs/…`);
- **todos los repositorios existentes**, incluido `sf_utils.py` (SF-14 solo se documenta);
- dependencias del proyecto (sin pyarrow, duckdb, tldextract ni SDKs hasta aprobar P08 y D-6);
- ningún collector, conexión a API ni credencial;
- las erratas E-1 a E-6 (se corrigen al aprobar).

---

## 13. Orden recomendado para la Fase 1B (tal como está en `ROADMAP.md`)

| Paso | Contenido | Justificación |
|---|---|---|
| 0 | contratos de adquisición: `Collection`, `RawArtifact`, enums de estado y disponibilidad, `Observation`, OI-003, catálogos, `code_version` = git SHA, migración del vertical slice, tests T-01…T-17 + test sin red | todo collector depende de estos contratos; cambiarlos después es más caro; se validan sin credenciales |
| 1 | imports sin API: **Screaming Frog** (mapeo verificado ES/EN), **run log GEO** y registro de mercado, **CSV de GSC** | sin credenciales ni coste; hay datos reales verificados (SF); valida la infraestructura de collections con fuentes reales |
| 2 | Google con credenciales: **GSC** Search Analytics, **CrUX**, **URL Inspection** (muestreo) | P0 y P1 core; primero contra fixtures grabados; la conexión real al final y con aprobación |
| 3 | **modelo SERP** + normalizer DataForSEO con respuestas grabadas + **storage en columnas** (P08) | primera fuente de volumen: exige storage columnar antes |
| 4 | **competidores**: `DeclaredCompetitor`, analyzer de presencia y overlap, regla de candidatos | depende de SERPs |
| 5 | **PSI** (campo y laboratorio separados), **GA4**, sitemap y robots | P1 restantes |
| 6 | JetOctopus, GBP, Uberall, Web Search | según disponibilidad del cliente |

Diferencia con el ejemplo de la petición: aquí Screaming Frog (import) va **antes** que la API de
GSC, y GA4 va después de DataForSEO. Motivo: primero lo que no necesita credenciales ni coste y
tiene verificación real. Si el revisor prioriza GA4 (§10), pasaría al paso 2.

---

## 14. Estado final

**APROBACIÓN NECESARIA** (no decidido por Claude):

1. **H-1:** renombrar `Source` → `RawArtifact` (y cómo tratar los `source_id` existentes: renombrar o alias).
2. **H-2:** entidad `Collection` + `CollectionStatus`, `AcquisitionOutcome`, `CoverageReport` (+ `import_metadata`).
3. **H-3:** raw bajo `collections/<collection_id>/raw/` (modifica ADR-022).
4. **H-4:** `Metric` → `Observation` (con `availability`, `measurement_kind`, `subject`).
5. **H-5 / ADR-P02 / OI-003:** elegir alternativa **A, B, C o D** (§9).
6. **H-6:** ampliar `SourceType`, o retirarlo en favor del catálogo (ligado a ADR-P03).
7. **H-7:** `Run` como "solo análisis" con `consumed_collection_ids`.
8. **H-8:** confirmar que `ProducerType` no cambia (sin valor `importer`).
9. **ADR-P01…P08:** aprobar, modificar o rechazar cada una (§3).
10. **ADR-P08:** si se acepta Parquet + DuckDB y cuándo (añade dependencias).
11. **D-3:** `CrawlResource` sustituye a `Page` o conviven.
12. **D-4:** modelo `Listing` sí o no (y cuándo).
13. **D-6:** Public Suffix List: dependencia `tldextract` o lista vendorizada.
14. **D-7:** proveedor de Web Search (o posponer).
15. **Nombre** `SERPItem` frente a `SERPResult` (E-5).
16. **Priorización** (§10): mantener la matriz o subir Website/native crawler y/o GA4 a P0; posición de GBP/Uberall según el perfil de clientes.
17. **Orden de la Fase 1B** (§13).
18. **Umbrales iniciales** de detección de competidores (X % y K queries) o dejarlos a configurar por proyecto.
19. **Fuentes con acceso real disponibles:** DataForSEO, JetOctopus, Uberall, GBP (y licencia de pago de SF sí o no).
20. **Alcance de SF:** aceptar la verificación con 19.8 gratuita como base del primer import o exigir antes la versión actual.
21. **Commit de la Fase 1A:** si se hace (y cuándo) el commit de los documentos de la 1A, incluidas las correcciones E-1…E-6.
22. **Especificación del repo padre:** si se actualiza con ADR-023/024 y la Fase 1A, o se deja en v3.1.

Tras entregar este informe, el trabajo se detiene hasta la revisión.
