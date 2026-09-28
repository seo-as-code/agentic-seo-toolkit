# Roadmap

```text
PHASE 0  Architecture, Contracts & Vertical Slice         (cerrada, commit 5ac51c9)
   ↓
PHASE 1A Data Sources, Search Intelligence & Collector Architecture (diseño)  (cerrada)
   ↓
PHASE 1B Adquisición: 1B.1 Collection/RawArtifact/infraestructura → collectors  ← siguiente (no iniciada)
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

## Fase 1B (no iniciada)

Siguiente paso, **único**: **Phase 1B.1 — Collection / RawArtifact / Acquisition Infrastructure**:
- `Collection`, `RawArtifact`, `CollectionStatus`, `AcquisitionOutcome`, `CoverageReport`, `DataAvailability`;
- provenance con `collection_ids` (ADR-026);
- `Run` como ejecución de análisis con `consumed_collection_ids`;
- catálogos de sources y capabilities;
- transporte fixture/mock;
- tests de contrato sin red (T-01…T-17).

Prerrequisito ya cumplido (ADR-033): `Source` (proveedor), `Collection` mínima, `RawArtifact` y
raw en `collections/<collection_id>/raw/`. La 1B.1 completa `Collection` (estado, cobertura,
intentos), `Run.consumed_collection_ids`, los catálogos y el transporte fixture/mock. Las fuentes se incorporan después, en el orden de prioridades
aprobado; el orden detallado se fijará al cerrar la 1B.1.

OI-001 y OI-002 quedaron cerrados en la Fase 0 (ADR-023, ADR-024). OI-003: diseño cerrado
(ADR-026, alternativa A), implementación en la 1B.1.

No implementar fases futuras sin su propia especificación aprobada.
