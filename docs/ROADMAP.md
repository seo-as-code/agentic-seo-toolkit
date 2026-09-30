# Roadmap

```text
PHASE 0  Architecture, Contracts & Vertical Slice         (cerrada, commit 5ac51c9)
   ↓
PHASE 1A Data Sources, Search Intelligence & Collector Architecture (diseño)  (cerrada)
   ↓
PHASE 1B Adquisición: 1B.1, 1B.2 y 1B.3a (cerradas) → 1B.3b Screaming Frog  ← siguiente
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

## Fase 1B

```text
1B.1  Collection / RawArtifact / Acquisition Infrastructure   (cerrada, ADR-034)
      ├── 1B.1.1 Collection / RawArtifact
      ├── 1B.1.2 Acquisition lifecycle
      └── 1B.1.3 Storage + idempotency
1B.2  Website / HTTP + Native Crawler                          (cerrada, ADR-035; solo adquisición)
1B.3a Crawl Normalization                                      (cerrada, ADR-036, ADR-037)
1B.3b Screaming Frog                                           ← siguiente (no iniciada)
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

**1B.3b — Screaming Frog (no iniciada; especificación BLOCKED).** Especificación:
`specifications/SF_INTEGRATION.md` (SPEC-SF-001; Round 3 completada, decisiones en ADR-036 enmienda A2 y ADR-038);
evidencia: `research/SCREAMING_FROG.md`. Estructura de `Collection.import_metadata` (OD-1): especificación
autorizada (V2; ADR-038 A1), implementación no autorizada. Bloqueantes (§30 de la especificación): registro del
rechazo de un import (OD-9 acotado) y representación del estado "mapeo no verificado" (OD-12); verificaciones V1 (filas no-2xx) y V-n (texto vacío frente a ausente); confirmación de la tabla
de columnas y de D-1f (OD-7). El alcance de los exports de enlaces (D-1c) no bloquea si se excluyen de la primera
integración. Coverage Analysis (comparar Collections con sitemap, GSC, SF) es una capacidad futura de ANALYSIS.

**Pendiente, fuera de la 1B.1:** `DataAvailability` (con `Observation`), `duplicate_of`,
campos de `Collection` diferidos (`mode`, `source_version`, `import_metadata`…), `Run.consumed_collection_ids`
(con la infraestructura de análisis), catálogos de sources y capabilities (1B.4), transporte fixture/mock y
tests de contrato de collectors.

OI-001 y OI-002 quedaron cerrados en la Fase 0 (ADR-023, ADR-024). OI-003: diseño cerrado
(ADR-026, alternativa A), implementación parcial (ADR-033, ADR-034; falta `Run.consumed_collection_ids`).

No implementar fases futuras sin su propia especificación aprobada.
