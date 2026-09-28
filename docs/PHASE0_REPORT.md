# Informe de cierre de la Fase 0

> **Nota posterior (ADR-033):** este informe describe la Fase 0 tal como se cerró. Desde ADR-033,
> `Source` es el **proveedor** (antes era el artefacto raw), el raw es `RawArtifact` y vive en
> `collections/<collection_id>/raw/` (antes `runs/<run_id>/raw/`). Ver `DECISIONS.md`.

Especificación: `parent-workspace/docs/specs/FASE-0-agentic-seo-toolkit.md` (v3.1) + cierre técnico (ADR-023, ADR-024).
Estado: **Fase 0 cerrada.** La Fase 1 no se ha iniciado.

## A. Archivos

- **Raíz:** `README.md`, `pyproject.toml`, `.gitignore`, `.env.example`, `.importlinter`,
  `config/project.example.yaml`, `scripts/export_schemas.py`, `tools/__init__.py`,
  `tools/import_contracts.py`.
- **`src/agentic_seo/`:**
  - `__init__.py`, `protocols.py`, `settings.py`, `logging.py`;
  - `models/` (20 módulos + `__init__.py`);
  - `catalog/` (`__init__.py`, `finding_codes.yaml`, `README.md`);
  - `normalizers/gsc_csv.py`, `analyzers/search_ctr.py`, `rules/__init__.py`, `rules/ctr_opportunity.py`;
  - `storage/filesystem.py`, `reports/assembler.py`, `reports/json_report.py`;
  - `__init__.py` + `README.md` en las 11 subcarpetas.
- **`tests/`:** `conftest.py` (vertical slice), `factories.py`, `test_models.py`,
  `test_config.py`, `test_architecture.py`, `test_provenance.py`, `test_vertical_slice.py`,
  `fixtures/gsc_sample.csv` (sintético, `example.com`).
- **`docs/`:** `ARCHITECTURE.md`, `DATA_MODEL.md`, `DECISIONS.md`, `ROADMAP.md`,
  `REUSE_INVENTORY.md`, `DATA_GOVERNANCE.md`, `PHASE0_REPORT.md`, `schemas/` (34 JSON Schema).

## B. Modelos

- **16 entidades:** Project, Run, Source, Evidence, Metric, Page, SearchPerformance,
  AnalyticsData, Entity, AIVisibilityObservation, Finding, Diagnosis, Recommendation, LLMCall,
  Experiment, AuditReport.
- **17 value objects:** Period, Provenance, TransformationStep, ValidationPlan, Outcome, Citation,
  EntityMention, EntityRelationship, EvidenceLink, ArmSpec, ExperimentResult, StepRecord,
  PendingAction, ErrorRecord, ToolSpec, ToolResult, RuleParams.
- **Resto:** estado `WorkflowState`; contenedor transitorio `RuleResult`; vista de lectura `AuditReportView`.

El propósito de cada modelo está en `DATA_MODEL.md`.

## C. Dependencias

- **Runtime:** `pydantic` (contratos), `pydantic-settings` (entorno + YAML; sustituye a python-dotenv), `pyyaml` (config y catálogo).
- **Desarrollo:** `pytest`, `ruff`, `mypy` (+ plugin pydantic), `types-PyYAML`, `import-linter`.
- El cierre técnico no añadió ninguna dependencia: el contrato propio usa la API de import-linter y la stdlib (`ast`).
- Sin pandas, sin SDKs de LLM, sin LangChain/LangGraph.

## D. Calidad (tras el cierre técnico)

| Comprobación | Resultado |
|---|---|
| `pytest` | **219 passed** |
| vertical slice (`test_vertical_slice.py` + `test_provenance.py`) | 25 passed |
| `ruff check src tests scripts tools` | sin errores |
| `ruff format --check` | 64 ficheros formateados |
| `mypy` (estricto en `models` y `protocols`) + `tools/import_contracts.py` | sin errores |
| `lint-imports` | **6 contratos, 6 cumplidos** |

Todos los contratos se han comprobado también en negativo: los tests escriben módulos de
prueba en una copia temporal del paquete y verifican que el contrato correspondiente se rompe.

## E. Decisiones

ADR-001 a ADR-024 en `DECISIONS.md`. El cierre técnico añade:
- **ADR-023:** `ProducerType.REPORTER` y un paso explícito de ensamblado en `AuditReport.provenance`.
- **ADR-024:** restricción de SDKs de Google/Gemini con import-linter:
  - contrato nativo: ningún SDK de Google fuera de collectors;
  - contrato propio `forbidden_external_submodules` para `google.genai` y similares, sin bloquear GSC/GA4.

## F. Reutilización

Ver `REUSE_INVENTORY.md`. Capacidades identificadas en:
- **SEO-as-Code:** GSC, GA4, CrUX, Screaming Frog, config de sitio y orquestador.
- **ai-seo-toolkit:** 12 módulos.
- **programmatic-seo:** planner basado en reglas.
- **geo-visibility-toolkit:** GEO Gauntlet y scoreboard.
- **inteligencia-mercado:** registro de medición.
- **ai-search-diagnostic-lab:** modelos y vocabulario de evidencia.

Hay 5 solapamientos que resolver antes de implementar.

## G. Asuntos abiertos y deuda técnica aceptada

### Asuntos abiertos

| ID | Estado | Detalle |
|---|---|---|
| OI-001 | **Cerrado** (ADR-023) | el informe registra su ensamblado como paso `reporter` (`input_hash = content_hash`) |
| OI-002 | **Cerrado** (ADR-024) | Gemini/GenAI prohibido en las capas deterministas; clientes GSC/GA4 permitidos en collectors |
| OI-003 | **Abierto** | `Provenance.run_id` singular. Se mantiene a propósito hasta el diseño multi-run/multi-source |

### Deuda técnica aceptada conscientemente

1. **OI-003:** un informe multi-run usa el primer run en su provenance, y `compose_provenance` rechaza mezclar runs.
2. **Escala del storage:**
   - un fichero por entidad;
   - cada fila guarda el provenance completo de sus pasos;
   - el `output_ids` del paso de normalización lista todas las filas.

   El slice tarda unos 10–16 s en Windows. Pendiente para Parquet/DuckDB (Fase 2).
3. **Validación en dos niveles (ADR-020):** las reglas que necesitan resolver IDs solo se
   aplican al ensamblar un informe. Una entidad válida puede formar parte de un informe inválido.
4. **`code_version`:** es la versión del paquete, no el git SHA.
5. **Contrato propio de import-linter:**
   - depende de la API pública de contratos de import-linter 2.x;
   - `lint-imports` debe ejecutarse desde la raíz del repo;
   - solo resuelve imports estáticos (no `importlib.import_module("google.genai")`).
6. **Estado de `REUSE_INVENTORY.md`:** es una valoración hecha leyendo el código, sin ejecutarlo.
7. **Retención del raw:** documentada en `DATA_GOVERNANCE.md`, no implementada.
8. **Spec del repo padre:** `parent-workspace/docs/specs/FASE-0-agentic-seo-toolkit.md` sigue en
   v3.1 y no recoge ADR-023/024. No se ha tocado para no modificar el repo padre. La fuente
   de verdad del cierre es este repo (`DECISIONS.md`).

## H. Pendiente para la Fase 1 (no iniciada)

- Adapters `Collector` + `Normalizer` de GSC sobre `scripts/gsc/gsc_fetch.py`.
- Normalizer de exportaciones de Screaming Frog (`sf_utils`).
- Collector de CrUX.
- Usar el git SHA como `code_version`.
- Confirmar el estado real de cada capacidad del inventario antes de escribir cada adapter.

## I. Verificación

```text
No agents implemented.
No external APIs connected.
No existing project modified.
No LangGraph/LangChain implemented.
No real client data used.
```
