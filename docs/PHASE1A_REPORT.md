# Informe de cierre de la Fase 1A

**Estado: PHASE 1A CLOSED** (diseño y decisiones). Las dos aclaraciones que quedaban (C-1, C-2)
se **cerraron** después, en ADR-033 (migración previa a la Fase 1B.1; ver §4).

Base: Fase 0 cerrada en `5ac51c9`. La Fase 1A es solo diseño: **ningún modelo, test ni
código de producción se ha cambiado**, no se ha conectado ninguna API y no se ha modificado
ningún repositorio existente.

---

## 1. Documentos de la Fase 1A

| Documento | Contenido |
|---|---|
| `SOURCE_INVENTORY.md` | qué aporta cada fuente, verificación, semántica de ausencia; A.5.1 = verificación de Screaming Frog 19.8 (exports reales ES/EN, 63 columnas, SF-1…SF-14) |
| `SOURCE_CAPABILITY_MATRIX.md` | §0 prioridades aprobadas; §1 matriz Source × Capability (incluye Website/HTTP); §2 conceptos de search intelligence |
| `COLLECTOR_ARCHITECTURE.md` | cadena canónica, Source/Capability, Collection/Run, idempotencia, provenance por tipo de objeto (§5.1), validación modelo frente a ensamblado (§5.2), ausencia y disponibilidad, tipos de medición, modelos, estado de H-1…H-8, ADRs, tests T-01…T-17 |
| `SEARCH_INTELLIGENCE.md` | modelo `SearchQuery` / `QuerySet` / `SERP` / `SERPResult`; features como tipos; DataForSEO; métricas; tests S-01…S-13 |
| `COMPETITOR_MODEL.md` | declarado frente a observado; señales; sin umbrales productivos; tests C-01…C-09 |
| `REUSE_PLAN.md` | REUSE / ADAPTER / REFACTOR / REWRITE / DO NOT IMPORT por capacidad |
| `PHASE1A_REVIEW.md` | revisión (registro histórico, previo a las decisiones) |
| `PHASE1A_REPORT.md` | este informe |
| `DECISIONS.md` | ADR-025…ADR-032 formalizadas; OI-003 actualizado |
| `ARCHITECTURE.md` | §8 arquitectura objetivo aprobada (no implementada) |
| `ROADMAP.md` | 1A cerrada; prioridades aprobadas; siguiente paso: 1B.1 |

## 2. Decisiones aprobadas

| Id | Decisión final |
|---|---|
| H-1 | **Modificada:** no se renombra `Source`. Source = proveedor; `RawArtifact` = entidad nueva; `Collection` = adquisición |
| H-2 | aprobada: `Collection` (+ `CollectionStatus`, `AcquisitionOutcome`, `CoverageReport`) |
| H-3 | aprobada: el raw pertenece conceptualmente a la collection |
| H-4 / P05 | aprobada con precisión: `Observation` generaliza; **`Metric` se conserva** |
| H-5 / OI-003 | aprobada: **alternativa A** (`collection_ids` en `Provenance`; `run_id` opcional en objetos de adquisición) |
| H-6 | aprobada en forma de **catálogos** (sources, capabilities); tipos pequeños y estables |
| H-7 | aprobada: `Run` = ejecución de análisis; consume varias collections |
| H-8 | **confirmación**, no cambio: `ProducerType` se mantiene (`REPORTER` → `AuditReport`, no `Evidence`) |
| P01–P07 | aceptadas → **ADR-025…ADR-031** |
| P08 | **diferida** → ADR-032 (sin Parquet, DuckDB ni pyarrow) |
| SERP | término preferido **`SERPResult`**; features como tipos o catálogo, no entidades |
| Competidores | declarados frente a candidatos observados; señales (`appearance_count`, `query_count`, overlap, posiciones, intención, features, dominio, entidad); **sin umbrales productivos** |
| Prioridades | P0: Website/HTTP, native crawler, GSC, GA4, Screaming Frog, CrUX · P1: PSI, Lighthouse, URL Inspection, DataForSEO/SERP, Web Search, JetOctopus, GBP, Uberall · P2: otras |
| Credenciales | no son requisito actual; patrón fixture/mock + API real |

## 3. Erratas de la revisión corregidas

| # | Corrección |
|---|---|
| E-1 | "Screaming Frog 21.x" → **19.8** (versión verificada) en `COLLECTOR_ARCHITECTURE.md` |
| E-2 | decisiones pendientes renumeradas sin huecos: **D-1** `CrawlResource` frente a `Page` · **D-2** `Listing` · **D-3** Public Suffix List · **D-4** proveedor de Web Search |
| E-3 | fila **Website / HTTP** añadida a la matriz |
| E-4 | prioridades de la matriz alineadas con las aprobadas (§0 + columna Priority) |
| E-5 | `SERPItem` → **`SERPResult`** en todos los documentos de diseño (se conserva en `PHASE1A_REVIEW.md` como registro histórico) |
| E-6 | H-8 presentada como **confirmación**, no como cambio estructural |

## 4. Aclaraciones C-1 y C-2 — **CERRADAS (ADR-033)**

Decisión del usuario tras el cierre de la 1A, implementada en el commit posterior a `566ce01`:
- **C-1:** el raw vive en `data/<project_id>/collections/<collection_id>/raw/`; `runs/<run_id>/` solo guarda el estado del análisis. Opción (a).
- **C-2:** `Source` es una **entidad persistida del proveedor**. Los campos físicos (`raw_location`, `raw_hash`, `collected_at` → `acquired_at`, `run_id` → `collection_id`) pasaron a `RawArtifact`, y `source_id` significa siempre el proveedor. Opción (b).

Texto original de las aclaraciones (histórico):

### C-1 — Ubicación física del raw
Las instrucciones de cierre contienen dos indicaciones que no encajan entre sí:
- la sección STORAGE mantiene `data/<project_id>/runs/<run_id>/raw/`;
- H-3 (aprobada) dice que el raw pertenece a la **Collection**, H-7 que Run es solo **análisis**, y la sección P08 habla de "almacenamiento RAW organizado por adquisición".

Opciones, sin decidir:
- (a) `collections/<collection_id>/raw/`;
- (b) mantener `runs/<run_id>/raw/` durante la 1B.1 como ubicación física, con el raw referenciado lógicamente desde la collection;
- (c) otra.

Mientras no se decida, el código sigue con el layout de la Fase 0 (ADR-022), que no se ha tocado.

### C-2 — Migración de la entidad `Source` de la Fase 0
H-1 fija que **Source = proveedor** y que no sustituye a RawArtifact. Pero la entidad `Source`
**implementada** en la Fase 0 es un raw artifact (`raw_location`, `raw_hash`, `run_id`,
`collected_at`) y la usan `Evidence.source_id`, `Metric.source_id`,
`SearchPerformance.source_id`, `AuditReport.source_ids`, `ingest_file` y el
`ReportAssembler`. Hay que decidir en la 1B.1 cómo se migra:
- (a) sus campos pasan a `RawArtifact` y `Source` se redefine como referencia al proveedor (id de catálogo);
- (b) `Source` pasa a ser una entidad persistida de proveedor, alimentada desde el catálogo;
- en ambos casos, qué pasa con los campos `source_id` existentes (renombrar a `raw_artifact_id`, o mantenerlos con el nuevo significado).

## 5. Estado de verificación

| Elemento | Estado |
|---|---|
| Screaming Frog Internal → All | **19.8 gratuita**, ES y EN verificados (63 columnas; SF-1…SF-14) |
| Otros exports de SF, versión de pago, versiones ≠ 19.8 | `VERIFICATION_REQUIRED` |
| GSC, CrUX, GBP Performance, DataForSEO, JetOctopus, Uberall | según `SOURCE_INVENTORY.md` (documentación oficial; campos no verificados marcados) |

## 6. Credenciales y servicios externos

```text
DataForSEO:           no requerida todavía
JetOctopus:           no requerida todavía
Uberall:              no requerida todavía
GBP:                  no requerida todavía
Screaming Frog paid:  no requerida todavía
```

No se han creado credenciales ni añadido secretos. Ninguna API externa es dependencia obligatoria.

## 7. Calidad

| Comprobación | Resultado |
|---|---|
| `pytest` | **219 passed** |
| `ruff check .` | sin errores |
| `ruff format --check .` | 80 ficheros ya formateados |
| `mypy .` | sin errores (45 ficheros: paquete + `scripts/` + `tools/`) |
| `mypy` (config del proyecto) | sin errores (42 ficheros) |
| `lint-imports` | 6 contratos, 6 cumplidos |

**Dos cambios no documentales, necesarios para que `mypy .` pase:**
1. `scripts/export_schemas.py`: anotación de tipo en la tupla de modelos (2 errores reales, sin cambio de comportamiento; los schemas exportados son idénticos).
2. `pyproject.toml` `[tool.mypy]`: `exclude = ["^tests/", "^data/", "^output/"]`.
   - `mypy .` amplía el alcance a `tests/`, que nunca estuvo dentro (la Fase 0 fijó `packages = ["agentic_seo"]`) y daba 98 errores de tipado en tests: funciones sin anotar, `str` pasado donde el modelo espera URL, imports vía `sys.path`.
   - La exclusión mantiene el alcance acordado en la Fase 0; **no corrige** esos errores. Tipar los tests queda como decisión abierta (deuda 10).

## 8. Deuda técnica

1. ~~C-1 y C-2~~ → cerradas en ADR-033.
2. **ADR-032 diferida:** JSONL por entidad no escalará a GSC, SERPs ni crawls grandes (riesgo aceptado).
3. **Observation frente a Metric:** el mecanismo concreto (especialización, vista o catálogo) se decide al implementarla.
4. **Papel final de `SourceType`** frente al catálogo de fuentes (ADR-027): por concretar.
5. **Decisiones D-1…D-4** abiertas (`CrawlResource` frente a `Page`, `Listing`, Public Suffix List, proveedor de Web Search). D-1 decidida después en ADR-036.
6. **Umbrales de competidores:** sin valores productivos; requieren experimentos y gold sets.
7. **Deudas heredadas de la Fase 0:** `code_version` sin git SHA; escala del storage; validación en dos niveles (ADR-020).
8. **Screaming Frog:** solo Internal → All verificado; `Muy difícil`↔`Very Hard` y la unidad de `Response Time` sin confirmar.
9. **Especificación del repo padre** (`parent-workspace/docs/specs/…`) sigue en v3.1 y no recoge las decisiones de la 1A (no se modifica el repo padre).
10. **Tests sin tipado estático:** decidido en ADR-034 (C-F). Los tests nuevos están tipados y dentro de mypy; solo los módulos de test heredados siguen excluidos, por nombre (deuda heredada).

## 9. Próximo paso

**Phase 1B.1 — Collection / RawArtifact / Acquisition Infrastructure: cerrada** (ADR-034; aclaraciones
C-A…C-H decididas por el usuario antes de implementar). **Phase 1B.2 — Website / HTTP + Native Crawler:
cerrada** (ADR-035). **Phase 1B.3a — Crawl Normalization: cerrada** (ADR-036, ADR-037). Siguiente: **Phase 1B.3b —
Screaming Frog**. Roadmap en `ROADMAP.md`.
