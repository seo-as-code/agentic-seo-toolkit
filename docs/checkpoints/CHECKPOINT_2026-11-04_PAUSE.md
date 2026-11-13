# Checkpoint de pausa — 2026-11-04

> **Propósito:** documento de traspaso para retomar el proyecto tras una pausa, con otro modelo, otra sesión u otra
> máquina, trabajando exactamente de la misma manera. Es una **foto del estado**, no una fuente de autoridad: si discrepa
> de `PROJECT_STATE.md`, `docs/DECISIONS.md` o las especificaciones, **ganan ellos**. Sustituye al checkpoint del
> 2026-09-30 (`CHECKPOINT_2026-09-30_SPEC-PIPE-001.md`, que queda como histórico).

## 0. Cómo retomar (orden de lectura obligatorio)

1. Este documento (contexto y forma de trabajo).
2. `AGENTS.md` (reglas del repositorio: SDD, estados, gates, confidencialidad).
3. `PROJECT_STATE.md` (estado vigente y siguiente acción autorizada).
4. `docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md` (SPEC-PIPE-001), sobre todo §4 (contratos C1–C10),
   §5 (invariantes P-1…P-19), §9 (plan por capas y autorización) y §11 (criterios de aceptación y plan de tests).
5. `docs/DECISIONS.md` (ADR-001…ADR-043).
6. `docs/PRODUCT_VISION.md` (North Star, DRAFT).
7. Comprobar el repo: `git log --oneline -3`, `git status --short` y ejecutar los checks (§6).

**No avanzar sin autorización explícita del propietario** para la tarea concreta (§3).

## 1. Qué es el proyecto

**Agentic SEO Toolkit**: plataforma profesional de auditoría e inteligencia **SEO, GEO y AI Visibility**. Entrada:
**URL/dominio + contexto de proyecto** (marca, competidores, mercados, idiomas, cuentas conectadas, prompts). Salida:
análisis trazable → findings → diagnóstico ‖ impacto de negocio → recomendaciones → plan de acción → informe /
dashboard / API → re-medición.

Cadena de procedencia: `Source → Collection → RawArtifact → Normalization (NormalizationOutcome) → Run → Analysis →
Finding → Diagnosis → Recommendation`. El RAW es inmutable (sha256). Todo resultado se traza hasta el dato adquirido.

**Cinco dominios** (dirección, `PRODUCT_VISION.md`): Technical & On-page SEO · Search Performance (GSC, GA4) · Search
Intelligence (SERPs, keywords, competidores; **DataForSEO como proveedor estratégico, no dependencia del núcleo**) ·
AI Visibility / GEO (respuestas de sistemas de IA como **adquisición**, `measurement_kind = ai_answer`) · Local &
Entity (GBP, Uberall). Comparten infraestructura de evidencia; **no** comparten modelos de dominio.

**Principios:** núcleo determinista primero (adquisición, normalización, métricas y reglas sin LLM); LLM y agentes
solo después de un evaluation harness y donde superen a un workflow fijo; LangGraph = capa de orquestación futura,
nunca el dominio; LangSmith = trazas/evaluación transversal, nunca source of truth; impacto de negocio etiquetado
OBSERVED / DERIVED / ESTIMATED / INFERRED; sin APIs de pago ni datos de cliente obligatorios.

## 2. Estado a 2026-11-04

**Repositorio:** `<repo-root>` · rama `master` · **sin remote** (no
hay push posible ni previsto) · HEAD `9c17a51` · working tree limpio (salvo este documento).

**Historial de fases (commits):**

| Commit | Contenido |
|---|---|
| `5ac51c9` | Fase 0: arquitectura, contratos, vertical slice offline (CSV sintético GSC → informe JSON) |
| `566ce01` | Fase 1A: decisiones de arquitectura (ADR-025…ADR-032) |
| `6de697d` | ADR-033: semántica de Source y ubicación del raw |
| `a206e6b` | 1B.1: infraestructura de adquisición (ADR-034) |
| `5d5f46b` | 1B.2: Website/HTTP + crawler nativo (ADR-035) |
| `dfe0772` | 1B.3a: modelo normalizado de crawl (ADR-036, ADR-037) |
| `d2c4422` | Gobernanza SDD (AGENTS.md, PROJECT_STATE.md, skills) |
| `55c00c7` | Revisión de integración de Screaming Frog (aparcada) |
| `a62c091` | Preparación como repo independiente |
| `c37a3d0` | Especificación de la infraestructura genérica; ADR-040…043 propuestas |
| `9c17a51` | **SPEC-PIPE-001 L0 implementada**; ADR-040/041 aceptadas; PRODUCT_VISION |

**Estado de especificaciones y decisiones:**

| Elemento | Estado |
|---|---|
| SPEC-PIPE-001 (adquisición + normalización genéricas) | `STATUS: VERIFIED`, `IMPLEMENTATION: AUTHORIZED` (2026-10-04). **L0 IMPLEMENTED + VALIDATED (2026-10-22). L1–L5 pendientes.** |
| SPEC-PIPE-002 (entrada al análisis: Run, Observation, Analyzer, Rule) | UNDER_REVIEW, NOT AUTHORIZED |
| ADR-001…ADR-039 | aceptadas (ADR-032 diferida) |
| ADR-040, ADR-041 | ACEPTADAS (2026-10-04); implementándose vía SPEC-PIPE-001 |
| ADR-042, ADR-043 | PROPUESTAS |
| SPEC-SF-001 (Screaming Frog) | BLOCKED y **aparcada** fuera del camino crítico |
| `PRODUCT_VISION.md` | DRAFT |

**Tests (última ejecución, 2026-10-22, tras L0):** 653 passed, 1 skipped; ruff, mypy e import-linter (8 contratos) en
verde. Baseline previo a L0: 602 passed, 1 skipped.

## 3. Forma de trabajar (reglas del propietario — obligatorias)

- **Ciclo SDD estricto:** DISCOVER → SPECIFY → VERIFY → DECIDE → AUTHORIZE → IMPLEMENT → TEST → VALIDATE → FREEZE.
  Estados válidos: DRAFT, UNDER_REVIEW, BLOCKED, VERIFIED, AUTHORIZED, IMPLEMENTED, VALIDATED, FROZEN. Un VERIFY PASS
  no acepta ADRs ni autoriza implementación. Implementar solo con VERIFIED + AUTHORIZED.
- **El propietario decide** (DECIDE, aceptar ADRs, AUTHORIZE, orden de trabajo). El agente analiza, propone,
  implementa lo autorizado y **para** ante cualquier decisión abierta.
- **Autorización explícita por tarea.** "Sí" a una tarea no autoriza la siguiente. Si el propietario dice "solo
  análisis" o "no modifiques archivos", no se toca nada. Ante una instrucción ambigua o con un placeholder sin
  rellenar, preguntar; no actuar.
- **Implementación por capas con gates:** cada capa IMPLEMENT → TEST → VALIDATE e informe (qué se implementó,
  ficheros, tests y resultado, regresiones, validación contra la especificación, si queda VALIDATED). Si una capa
  falla: **STOP** y clasificar como *implementation defect*, *specification contradiction*, *missing contract*,
  *unresolved decision* o *test defect*.
- **No resolver decisiones abiertas con abstracciones especulativas.** No cambiar la arquitectura sin decisión.
- **Commits solo cuando el propietario lo pida; nunca push** (no hay remote). No reescribir historia.
- **Etiquetas epistémicas:** [F] hecho, [O] observado, [I] inferido, [H] hipótesis, [VR] verificación requerida,
  [R] recomendación. Nunca promover [H]/[I] a [F]. "UNCERTAINTY → STOP".
- **Contradicciones:** formato CONTRADICTION / Existing decision / New requirement / Conflict / Options / Recommended
  option, y parar.
- **Diagnóstico:** distinguir VERIFICADO (inspección directa) / DOCUMENTADO / INFERIDO / PENDIENTE; no dar por hecho
  algo solo porque lo diga un documento: comprobar código y tests.
- **Confidencialidad:** nunca nombres de cliente, dominios rastreados reales ni ids de cliente en docs, tests o
  salidas; solo fixtures sintéticos (`example.com`). `data/sf_sample/` es confidencial, git-ignorado, nunca en repo,
  tests ni docs.
- **Prohibido en el núcleo:** LangGraph, LangChain, LLMs, agentes, Parquet, DuckDB, pyarrow; credenciales, secretos,
  servicios de pago o APIs externas obligatorias.
- **No** reducir el alcance de los tests, **no** ampliar exclusiones de mypy, **no** modificar repos hermanos
  (otros proyectos del propietario).
- **Idioma:** el propietario escribe en español; informes en español, código y docstrings en inglés, documentación
  del repo mayoritariamente en español.
- **Skills del repo** (`.claude/skills/`): `architecture-decision` y `source-integration-protocol` (solo análisis;
  terminan con IMPLEMENTATION: NOT AUTHORIZED).

## 4. SPEC-PIPE-001 — plan por capas

| Capa | Contenido | Estado |
|---|---|---|
| L0 | modelos y enums (`Collection.mode`/`import_metadata`, `NormalizationOutcome`, `DiscardReason`, `MeasurementKind`, `mapping_unverified`, schemas, tests) | **VALIDATED** |
| L1 | catálogos YAML versionados (`sources.yaml`, `capabilities.yaml`) + tipos + cargador con `CatalogSet` inyectable; producción **solo** `native_crawler` | **siguiente** |
| L2 | contrato de collector por catálogo; comprobación `mode ∈ modes[]` al crear la Collection; tarea genérica de importación; transporte de fixtures | pendiente |
| L3 | `protocols`: `CollectionNormalizer` (se retira `Normalizer`), `RawReader` movido desde `normalizers`, `NormalizationReader`, `NormalizationStore`; `NormalizationDriver`; migración de `HttpExchangeNormalizer` a descartes (C10) | pendiente |
| L4 | índices internos de storage; implementación de `NormalizationReader`/`NormalizationStore` (C9) | pendiente |
| L5 | tests de contrato (T-01, 02, 04, 05; T-03, 07, 09 reinterpretados) y **dominio de prueba `fixture`** (slice de la Fase 0 movido a `tests/`) | pendiente |
| FREEZE | alinear `ROADMAP.md`, `catalog/README.md` y docs | pendiente |

**L1 en detalle (propuesto, pendiente de autorización):**

- `src/agentic_seo/catalog/sources.yaml` con `version`: fuente `native_crawler` (`id`, `vendor`, `access_mode`,
  `auth`, `cost_model`, `terms_notes`, `capabilities[]`).
- `src/agentic_seo/catalog/capabilities.yaml` con `version`: `http.page_fetch`, `crawl.page_inventory`, `crawl.robots`,
  `crawl.sitemap`; cada una `measurement_kind: crawl_observation`, `canonical_models`, `subject_kind: url`, modo
  `crawl` con `normalizer_id: normalizers.http_exchange`, **sin** clave `absence_semantics`.
- Tipos (`SourceDescriptor`, `CapabilityDescriptor`, `CatalogSet`) y cargador en `catalog/`, mismo patrón que
  `finding_codes.yaml` (PyYAML ya es dependencia; `*.yaml` ya se empaqueta).
- `tests/test_catalog.py`: carga y versión; ids fuera de catálogo rechazados; producción sin `fixture`, `search.*` ni
  `fixture.*`; `measurement_kind` ∈ enum; sin `absence_semantics` (P-17); sin versión de catálogo de importación en
  la capability (P-18); `CatalogSet` de prueba inyectable.
- Fuera de alcance: relación `access_mode` ↔ `mode`, estructura de `absence_semantics`, retirada de `SourceType`.

**Estado intermedio a respetar (L5 → SPEC-PIPE-002 M3):** `SearchCtrAnalyzer`, `CtrOpportunityRule` y
`SEARCH.CTR_BELOW_EXPECTED` siguen en `src` hasta M3; `tests/test_vertical_slice.py` y `tests/test_provenance.py` deben
seguir en verde (se adaptan, no se eliminan). En L3, los cuatro tests de `tests/test_crawl_normalization.py` que hoy
esperan `ExchangeIntegrityError` pasan a comprobar descartes.

## 5. Decisiones de implementación de L0 (ya en el código)

1. `ImportCatalogRef` usa `catalog_id` + `version` (un value object no puede tener `id`, ADR-016; hay test).
2. `objects_digest` / `inputs_digest` = sha256 del JSON canónico de la lista ordenada (`digest_of_sorted`);
   `EMPTY_DIGEST` para cero objetos.
3. Id del registro: `deterministic_id("nout", collection_id, normalizer_id, normalizer_version)`; solo revisión 1.
4. Provenance del registro: `run_id = None`, `collection_ids == [collection_id]`, exactamente un `TransformationStep`
   del normalizer y versión.
5. `import_metadata`: solo validación estructural en el modelo; que la evidencia `artifact_verified` sea un raw de la
   misma Collection y la conformidad con el catálogo se deciden en normalización/store. Grupos de entradas con un
   solo nivel de anidamiento; un `null` JSON no cuenta como valor conocido.
6. `import_metadata` **no** entra en la huella; `mode` sí.
7. Tests: el slice de la Fase 0 usa `import_export` con sobre mínimo `fixture.performance_csv`/1; `tests/factories.py`
   usa `pull_api` por defecto; el crawler nativo crea Collections en modo `crawl`.
8. `_fingerprint_from_data` devuelve `""` si falta un campo de identidad, para que el error sea de validación y no
   `KeyError`.

## 6. Comandos y particularidades del entorno

Desde la raíz del repo (Windows; Git Bash disponible):

```bash
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
.venv/Scripts/lint-imports.exe
.venv/Scripts/ruff.exe check src tests scripts tools
.venv/Scripts/mypy.exe
.venv/Scripts/python.exe scripts/export_schemas.py   # regenera docs/schemas/ tras cambiar modelos
```

- Los tests no usan red (T-17 bloquea sockets) y escriben solo en directorios temporales y `__pycache__`.
- `ruff format --check .` marca `docs/history/FASE-0-agentic-seo-toolkit.md` (preexistente, no forma parte de los
  checks del README).
- Working tree en CRLF con índice LF (autocrlf): los avisos "LF will be replaced by CRLF" son normales.
- En tracebacks pueden aparecer rutas antiguas (`parent-workspace\agentic-seo-toolkit`) por bytecode cacheado del
  traslado; el paquete importado es el del repo actual (instalación editable).
- Los heredocs largos en Bash pueden fallar; para ediciones grandes escribir un script en el scratchpad y ejecutarlo.
- Al editar con scripts, conservar los finales de línea del fichero.

## 7. Abierto (no resolver sin decisión del propietario)

**SPEC-PIPE-001 §8 (no bloquean L1–L5):** desempate de cuerpos idénticos (I-13); retirada de `SourceType`; estructura
de `absence_semantics`; `measurement_kind` por capability o por salida; representación de ausencia de campos;
ubicación de `DiscardedUnit`; relación `access_mode` ↔ `mode`; consumo de la normalización por un Run; Screaming Frog.

**OPEN FOR PIPE-002:** (1) M0 duplica `MeasurementKind`, que ya existe en código desde L0; (2) A4.1 presupone
`measurement_kind` por capability; (3) `RuleContext` presupone una estructura de `absence_semantics`. PIPE-002 se
alinea con PIPE-001, nunca al revés.

**Producto (`PRODUCT_VISION.md` §14):** consultor vs SaaS; orden de verticales tras el slice 0; arquitectura de
adquisición de proveedores de IA (choca con import-linter contratos 4/6 y ADR-024, que prohíben SDKs de LLM y
`google.genai` en collectors); LLM como objeto de medición vs intérprete (tensión con ADR-014); nivel de automatización
de acciones; modelo comercial; rendering de JavaScript; alcance de Search Intelligence y combinación de DataForSEO.

## 8. Camino previsto

1. SPEC-PIPE-001: L1 → L2 → L3 → L4 → L5 → FREEZE (cada capa con autorización/gate).
2. Re-VERIFY de SPEC-PIPE-002 contra PIPE-001 validada; DECIDE ADR-042/043; AUTHORIZE; M0–M3.
3. Slice 1 (dirección): URL → crawl → normalización → SEO técnico → findings → recomendaciones → informe.
4. Después (orden abierto): Search Intelligence (DataForSEO), GSC/GA4/CrUX/PSI + impacto, AI Visibility / Local;
   evaluation harness antes de cualquier LLM crítico; capa agentic al final.

## 9. Proyectos relacionados (separados)

- Existen otros proyectos del propietario (scripts previos y un laboratorio de investigación de recuperación) que
  este repositorio no importa ni modifica (ADR-001, ADR-008, ADR-015). Sus rutas y su estado se omiten en la versión
  pública.

## 10. Siguiente acción

**IMPLEMENT L1 de SPEC-PIPE-001**, solo cuando el propietario lo autorice explícitamente. Antes: leer §0, ejecutar los
checks (§6) y confirmar el verde.
