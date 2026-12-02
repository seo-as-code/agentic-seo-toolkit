# Roadmap

> **Nota de nomenclatura (diciembre de 2026):** «GEO Gauntlet» se publicó como [ai-visibility-benchmark](https://github.com/seo-as-code/ai-visibility-benchmark) y «AI Search Diagnostic Lab» como [glassbox-ai-search](https://github.com/seo-as-code/glassbox-ai-search). Este documento conserva los nombres originales porque es un registro histórico.

```text
PHASE 0  Architecture, Contracts & Vertical Slice         (cerrada, commit 5ac51c9)
   ↓
PHASE 1A Data Sources, Search Intelligence & Collector Architecture (diseño)  (cerrada)
   ↓
PHASE 1B Adquisición: 1B.1, 1B.2 y 1B.3a (cerradas); 1B.3b Screaming Frog aparcada
         ← siguiente: infraestructura genérica compartida (SPEC-PIPE-001 + SPEC-PIPE-002, en especificación)
   ↓
PHASE 2  Normalization & Analysis (almacenamiento columnar: ADR-032 diferida)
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

## Principios de secuencia

- La **evaluación va antes que la interpretación con LLM**: ningún `Interpreter` entra sin
  un harness que mida su calidad frente a un gold set.
- **Criterio de entrada de la Fase 7:** un agente solo se introduce para decisiones que un
  workflow fijo no resuelve bien, medido contra el harness de la Fase 4.
- **Regla de no duplicación:** antes de cada capacidad nueva, consultar `REUSE_INVENTORY.md`
  (buscar → evaluar → adapter/refactor → solo entonces código nuevo).

## Fase 1A (cerrada)

Entregables: `SOURCE_INVENTORY.md`, `SOURCE_CAPABILITY_MATRIX.md`, `COLLECTOR_ARCHITECTURE.md`,
`REUSE_PLAN.md`, `SEARCH_INTELLIGENCE.md`, `COMPETITOR_MODEL.md`; revisión en
`PHASE1A_REVIEW.md` (registro histórico); estado final en `PHASE1A_REPORT.md`.

- Decisiones: ADR-025 a ADR-031 aceptadas y ADR-032 (almacenamiento columnar) diferida (`DECISIONS.md`).
- Sin código de producción, sin conexiones externas.
- Aclaraciones C-1 y C-2 **cerradas** en ADR-033 (Source = proveedor persistido; raw en `collections/<collection_id>/raw/`).

## Prioridades aprobadas de fuentes (Fase 1B)

- **P0:** Website/HTTP · native lightweight crawler · Google Search Console · Google Analytics 4 · Screaming Frog · CrUX.
- **P1:** PageSpeed Insights · Lighthouse · URL Inspection · DataForSEO/SERP · Web Search · JetOctopus · Google Business Profile · Uberall.
- **P2:** otras fuentes que se incorporen después (GEO Gauntlet run log, registro de mercado, Rich Results, proveedores LLM…).

Ninguna credencial externa es requisito actual: todo se valida primero con fixtures, exports
o datos de prueba, y las credenciales reales llegan después mediante integration tests.

## Secuencia de desarrollo (tras aparcar Screaming Frog)

Decidida por el usuario el 2026-09-30. Sustituye el orden de fuentes de la lista de la Fase 1B como camino crítico.

1. **Infraestructura genérica compartida**, diseñada y estabilizada antes de cualquier fuente nueva:
   `Source → Collection → RawArtifact → Normalizer → NormalizationOutcome → Run → Analyzer → Observation`.
   Se especifica de forma conjunta en dos documentos:
   - [`specifications/PIPELINE_ACQUISITION_NORMALIZATION.md`](specifications/PIPELINE_ACQUISITION_NORMALIZATION.md)
     (SPEC-PIPE-001: catálogos, contratos de collector y de normalización, `NormalizationOutcome`, `mapping_unverified`;
     incluye la 1B.4 y la implementación de ADR-039);
   - [`specifications/ANALYSIS_ENTRY.md`](specifications/ANALYSIS_ENTRY.md) (SPEC-PIPE-002: entradas del Run,
     `Analyzer`, `Observation`, `DataAvailability`; cierra OI-003).

   Se implementa por capas: primero SPEC-PIPE-001 y después SPEC-PIPE-002.
2. **Validación de la arquitectura con el vertical slice del crawler nativo**, sin fuentes nuevas.
3. **Dominio Search/SEO (GSC):** importación, normalización, `SearchPerformance`, análisis y findings de Search/SEO.
   Hasta esta fase, GSC solo se usa como caso de referencia conceptual para validar el contrato genérico de
   importación (SPEC-PIPE-001 §10); no se implementa.
4. **Dominio AI Visibility (GEO):** importación, normalización, observaciones de AI visibility, métricas y findings de
   AI Visibility. Fase independiente y posterior; **no se adelanta** (prioridad P2 sin cambios). La naturaleza de
   `AIVisibilityObservation` sigue abierta: se decide después del contrato general de `Observation` y del análisis
   del dominio GEO.

Reglas de separación:

- GSC y GEO son **dominios independientes**. Reutilizan la infraestructura genérica de adquisición, normalización y
  análisis, pero **no comparten** modelos de dominio, métricas ni lógica de análisis.
- No se implementan simultáneamente por defecto. Que puedan planificarse en paralelo no significa que se mezclen.
- Screaming Frog sigue aparcada (1B.3b) y no forma parte de esta secuencia.

## Fase 1B

```text
1B.1  Collection / RawArtifact / Acquisition Infrastructure   (cerrada, ADR-034)
      ├── 1B.1.1 Collection / RawArtifact
      ├── 1B.1.2 Acquisition lifecycle
      └── 1B.1.3 Storage + idempotency
1B.2  Website / HTTP + Native Crawler                          (cerrada, ADR-035; solo adquisición)
1B.3a Crawl Normalization                                      (cerrada, ADR-036, ADR-037)
1B.3b Screaming Frog                                           (aparcada: fuera del camino crítico; especificación BLOCKED)
1B.4  Source / Capability Catalog + Collector Contracts
1B.5  GSC
1B.6  GA4
1B.7  CrUX
…     resto de fuentes según las prioridades aprobadas
```

**1B.1 (cerrada):** `Collection` con ciclo de vida (`requested → acquiring → complete | partial | failed`;
`not_attempted`), `CollectionAttempt` con `AcquisitionOutcome`, `request_fingerprint`, `raw_artifact_ids`;
`ingest_bytes`/`read_raw_bytes`; aislamiento por proyecto; reconocimiento de peticiones y contenido
repetidos sin fusión; revisiones append-only (ADR-033, ADR-034).

**1B.2 (cerrada):** Source `native_crawler` (`http.page_fetch`, `crawl.page_inventory`, `crawl.robots`,
`crawl.sitemap`); `HttpTransport` real (stdlib) y fake; `AcquisitionRunner`; `CoverageReport`; robots RFC 9309;
sobre HTTP + cuerpo como raws; T-17 (sin red en tests). Sin normalizers ni modelos de crawl.

**1B.3a — Crawl Normalization (cerrada):** D-1 decidida (ADR-036): `CrawlResource` + `HttpResponseFacts` +
`document_status` + `unavailable`, `HtmlDocument` + `Link`; `LinkEdge` solo en análisis; `Page` sustituido.
Normalizer nativo por intercambio (sobre + cuerpo) con identidad determinista y `put_idempotent` (ADR-037).

**1B.3b — Screaming Frog (no iniciada; especificación BLOCKED; APARCADA fuera del camino crítico).** Especificación:
`specifications/SF_INTEGRATION.md` (SPEC-SF-001; Round 3 completada, decisiones en ADR-036 enmienda A2, ADR-038 y
ADR-039); evidencia: `research/SCREAMING_FROG.md`. Estructura de `Collection.import_metadata` (OD-1): especificación
autorizada (V2; ADR-038 A1), implementación no autorizada. Los bloqueos de arquitectura están cerrados: registro del
rechazo de un import (OD-9 acotado) y estado "mapeo no verificado" (OD-12) decididos en ADR-039. Quedan pendientes de
evidencia o confirmación (§30 de la especificación): V1 (filas no-2xx, B-4), V-n (texto vacío frente a ausente, B-5) y
la confirmación de la tabla de columnas y de D-1f (OD-7, B-6). **Ninguna implementación de Screaming Frog está
autorizada**, ningún otro trabajo del Toolkit depende de esta integración y nada nuevo puede exigir datos de Screaming
Frog mientras siga aparcada. El alcance de los exports de enlaces (D-1c) no bloquea si se excluyen de la primera
integración. Coverage Analysis (comparar Collections con sitemap, GSC, SF) es una capacidad futura de ANALYSIS.

**ADR-039 (aceptada, no implementada; genérica para todas las fuentes):** `NormalizationOutcome` mínimo por
(Collection, normalizer, versión) y nivel `mapping_unverified` en `Unavailability`. Su implementación, cuando se
autorice, empieza por el normalizer del crawler nativo y no reactiva la 1B.3b.

**Pendiente, fuera de la 1B.1:** `DataAvailability` (con `Observation`), `duplicate_of`,
campos de `Collection` diferidos (`mode`, `source_version`, `import_metadata`…), `Run.consumed_collection_ids`
(con la infraestructura de análisis), catálogos de sources y capabilities (1B.4), transporte fixture/mock y
tests de contrato de collectors.

OI-001 y OI-002 quedaron cerrados en la Fase 0 (ADR-023, ADR-024). OI-003: diseño cerrado
(ADR-026, alternativa A), implementación parcial (ADR-033, ADR-034; falta `Run.consumed_collection_ids`).

No implementar fases futuras sin su propia especificación aprobada.
