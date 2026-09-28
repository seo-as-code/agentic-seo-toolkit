# Roadmap

```text
PHASE 0  Architecture, Contracts & Vertical Slice         ← actual (completada)
   ↓
PHASE 1  Data Sources & Collectors (adapters sobre scripts existentes)
   ↓
PHASE 2  Normalization & Analysis (+ Parquet/DuckDB)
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

## Fase 1 (siguiente, no iniciada)

Ver el informe final de la Fase 0, apartado H. Resumen:
- adapters `Collector` + `Normalizer` para GSC sobre `scripts/gsc/gsc_fetch.py`;
- adapters para exportaciones de Screaming Frog (`scripts/sf/sf_utils.py`) y CrUX;
- decidir cómo se versiona `code_version` (git SHA) al ejecutar desde el repo.

OI-001 y OI-002 quedaron cerrados en el cierre técnico de la Fase 0 (ADR-023, ADR-024).
OI-003 (provenance multi-run) queda para el diseño multi-run/multi-source de una fase futura.

No implementar fases futuras sin su propia especificación aprobada.
