# Agentic SEO Toolkit

> **Fase 0 — Arquitectura, contratos y vertical slice.** Especificación: [`docs/history/FASE-0-agentic-seo-toolkit.md`](docs/history/FASE-0-agentic-seo-toolkit.md) (v3.1, registro histórico).

## Qué es

Una arquitectura experimental para construir un sistema **agentic de auditoría SEO + GEO**
que sea modular, auditable y reproducible. En esta fase define:

- **contratos de datos** tipados y versionados (Pydantic v2) para fuentes, datos normalizados,
  métricas, evidencia, findings, diagnósticos, recomendaciones, experimentos e informes;
- **provenance** como modelo: cada resultado se puede trazar hasta el `sha256` del dato raw;
- **protocolos de capa** (`Collector`, `Normalizer`, `Analyzer`, `Rule`, `Interpreter`,
  `Repository`, `Reporter`);
- **separación de capas verificada automáticamente** con `import-linter`;
- un **vertical slice offline** (CSV sintético de GSC → informe JSON) que demuestra que los
  contratos encajan de extremo a extremo.

## Qué NO es todavía

- No es un agente ni contiene lógica agentic.
- No es un crawler completo: el native crawler (ADR-035) es ligero, solo adquiere raw y no sustituye a Screaming Frog.
- No es una plataforma SaaS.
- No es un auditor automático: no conecta ninguna API ni ejecuta auditorías reales.
- No es un sistema LangGraph/LangChain.

## Arquitectura

```text
RAW DATA (inmutable, sha256)
   ↓  collectors      una Collection (adquisición) → RawArtifacts en collections/<collection_id>/raw/
NORMALIZED DATA
   ↓  normalizers     raw → modelos internos (SearchPerformance…)
ANALYSIS
   ↓  analyzers       modelos → Metric (sin juicios)
RULES
   ↓  rules           Metric + umbrales de config → Evidence + Finding (deterministas)
FINDINGS
   ↓  interpreters    (futuro, LLM trazado con LLMCall) → borradores de Diagnosis
DIAGNOSIS
   ↓
RECOMMENDATION        tickets con criterios de aceptación y plan de re-medición
   ↓
REPORTS               AuditReport (manifiesto de refs fijadas) → ReportAssembler → Reporter
   ↓
AGENT DECISION        (futuro) agents/workflows coordinarán estas capacidades
```

**Source** identifica quién proporciona los datos; **Collection** identifica la adquisición;
**RawArtifact** identifica lo que se adquirió; **Run** identifica el análisis que se ejecuta sobre
esas adquisiciones. El raw vive en `data/<project_id>/collections/<collection_id>/raw/` y
`source_id` significa siempre el proveedor (ADR-033). Una Collection sigue el ciclo
`requested → acquiring → complete | partial | failed` (o `not_attempted`), registra sus intentos y su
`request_fingerprint`, y el storage impide mezclar proyectos (ADR-034).

Los **agentes** (Fase 7) observarán `WorkflowState`, elegirán herramientas descritas con
`ToolSpec` y evaluarán `ToolResult`. Solo se introducirán donde superen a un workflow
determinista (ver `docs/ROADMAP.md`).

## Quickstart

Requiere Python ≥ 3.11.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"      # en Linux/macOS: .venv/bin/python
.venv/Scripts/python -m pytest                       # incluye el vertical slice
.venv/Scripts/lint-imports                           # 8 contratos (ejecutar desde la raíz del repo)
.venv/Scripts/ruff check src tests scripts tools
.venv/Scripts/mypy
.venv/Scripts/python scripts/export_schemas.py       # regenera docs/schemas/
```

El vertical slice se ejecuta en `tests/conftest.py::run_vertical_slice` y se verifica en
`tests/test_vertical_slice.py` y `tests/test_provenance.py`.

Configuración: copia `config/project.example.yaml` a `config/<proyecto>.yaml` y, si hace
falta, `.env.example` a `.env`. Funciona sin ninguno de los dos y sin credenciales.

## Mapa del repositorio

```text
src/agentic_seo/
├── models/        contratos de datos (no importa nada más del paquete)
├── protocols.py   interfaces de capa + RuleParams / RuleResult
├── settings.py    configuración (defaults < YAML < entorno)
├── logging.py     logging estructurado (JSON) con redacción de secretos
├── catalog/       catálogo de códigos de finding
├── sources/       descriptores de fuentes (vacío en Fase 0)
├── collectors/    native_crawler.py (http.* y crawl.*), http_transport.py, runner.py (ciclo de vida)
├── normalizers/   gsc_csv.py (slice), http_exchange.py (crawl nativo → CrawlResource/HtmlDocument)
├── analyzers/     search_ctr.py (slice)
├── rules/         ctr_opportunity.py (slice)
├── interpreters/  capa LLM (vacío en Fase 0)
├── agents/        (vacío en Fase 0)
├── workflows/     (vacío en Fase 0)
├── storage/       filesystem.py: entidades append-only, ciclo de vida de Collection, raw por collection
├── web/           lógica web pura: URLs, robots.txt (RFC 9309), enlaces, sitemaps, extracción HTML, cabeceras
└── reports/       assembler.py + json_report.py
tests/             tests de modelos, config, arquitectura, provenance y slice
scripts/           export_schemas.py
tools/             contrato propio de import-linter (dev tooling, no se distribuye)
docs/              ARCHITECTURE, DATA_MODEL, DECISIONS, ROADMAP, REUSE_INVENTORY,
                   DATA_GOVERNANCE, schemas/
```

## Documentación

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): capas, flujo de datos y provenance.
- [docs/DATA_MODEL.md](docs/DATA_MODEL.md): modelos, taxonomías y semántica de `confidence`.
- [docs/DECISIONS.md](docs/DECISIONS.md): ADR-001 a ADR-039, ADR-040 a ADR-043 propuestas, y asuntos abiertos (OI-003).
- [docs/ROADMAP.md](docs/ROADMAP.md): fases 0 a 8.
- [docs/REUSE_INVENTORY.md](docs/REUSE_INVENTORY.md): capacidades reutilizables de los proyectos existentes.
- [docs/DATA_GOVERNANCE.md](docs/DATA_GOVERNANCE.md): confidencialidad, PII y retención.
- [docs/PHASE0_REPORT.md](docs/PHASE0_REPORT.md): informe de cierre de la Fase 0 (calidad, asuntos abiertos, deuda aceptada).

Fase 1A (diseño de adquisición, cerrada; sin implementar):
- [docs/PHASE1A_REPORT.md](docs/PHASE1A_REPORT.md): estado final y decisiones aprobadas de la Fase 1A (C-1/C-2 cerradas en ADR-033; 1B.1 cerrada en ADR-034).
- [docs/COLLECTOR_ARCHITECTURE.md](docs/COLLECTOR_ARCHITECTURE.md): Source / Collection / RawArtifact / Run, provenance, ausencia de datos.
- [docs/SOURCE_INVENTORY.md](docs/SOURCE_INVENTORY.md) y [docs/SOURCE_CAPABILITY_MATRIX.md](docs/SOURCE_CAPABILITY_MATRIX.md): fuentes, capacidades y prioridades.
- [docs/SEARCH_INTELLIGENCE.md](docs/SEARCH_INTELLIGENCE.md) y [docs/COMPETITOR_MODEL.md](docs/COMPETITOR_MODEL.md): modelo SERP y de competidores.
- [docs/REUSE_PLAN.md](docs/REUSE_PLAN.md): reutilización de los repos existentes.
- [docs/PHASE1A_REVIEW.md](docs/PHASE1A_REVIEW.md): revisión (registro histórico).
