# Documentos históricos

Registros cerrados que se conservan por trazabilidad. **No son normativos**: la arquitectura
vigente está en `docs/DECISIONS.md` (ADRs), las especificaciones activas en `docs/specifications/`
y el estado del proyecto en `PROJECT_STATE.md`. Estos archivos no se editan; si algo cambia, se
registra en un ADR o en una especificación nueva.

## FASE-0-agentic-seo-toolkit.md

- **Qué es:** la especificación original de la Fase 0 (v3.1), aprobada por el usuario, con la que
  se implementó el commit `5ac51c9` ("Phase 0: architecture, contracts and offline vertical slice").
- **Origen:** `parent-workspace/docs/specs/FASE-0-agentic-seo-toolkit.md`, en el directorio de trabajo
  del repositorio padre (SEO-as-Code-Toolkit), donde estaba sin seguimiento de git. El original no
  se ha modificado.
- **Fecha:** última modificación del original el 2026-09-28 a las 17:01 (+02:00), una hora antes del
  commit de la Fase 0.
- **Copia:** idéntica byte a byte al original. SHA-256:
  `265d50c989326ceb97bbe0b5bd6e4193142fff6edcc7ad4a9408857822c14fac` (56 118 bytes).

### Partes superadas por decisiones posteriores

La especificación se conserva tal cual. Estas partes ya no describen el sistema vigente:

| Sección de la especificación | Qué decía | Qué rige ahora |
| --- | --- | --- |
| §1 Ubicación | carpeta `parent-workspace/agentic-seo-toolkit/` | repositorio independiente (ADR-007: repo git propio y sin remoto); la carpeta que lo contiene no forma parte de la arquitectura |
| §7.3 Source | `Source` como fichero raw (`raw_location`, `raw_hash`, `collected_at`, `run_id`) | `Source` = proveedor; `Collection` = adquisición; `RawArtifact` = bytes adquiridos (ADR-025, ADR-033, ADR-034) |
| §19 Almacenamiento | raw en `runs/<run_id>/raw/` | raw en `collections/<collection_id>/raw/` del proyecto (ADR-033); ciclo de vida de `Collection` e idempotencia (ADR-034, ADR-037) |
| §9.2 Page | modelo `Page` | `CrawlResource` + `HttpResponseFacts` + `HtmlDocument` + `Link` (ADR-036) |
| §20 Gobierno de datos | alineado con las reglas de confidencialidad de otro repositorio | `docs/DATA_GOVERNANCE.md` es autocontenido y es la fuente normativa |
| §25 Decisiones | ADR-001 a ADR-022 | siguen en `docs/DECISIONS.md`, ampliadas por ADR-023 y posteriores |

La gobernanza SDD del repositorio (`AGENTS.md`, estados de especificación, `PROJECT_STATE.md`) es
posterior a esta especificación y no se aplica retroactivamente a ella.
