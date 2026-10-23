# Checkpoint — 2026-09-30 — SPEC-PIPE-001 / ADR-040 / ADR-041

> **Qué es:** checkpoint técnico para retomar el trabajo. **No** es autoridad: si el repositorio ha cambiado, manda el
> repositorio. **No** es una decisión ni cambia estados. Al retomar, leer primero (en este orden): `AGENTS.md`,
> `PROJECT_STATE.md`, este checkpoint, `docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md` (SPEC-PIPE-001),
> ADR-040 y ADR-041 en `docs/DECISIONS.md`, `git status` y `git log` reciente.
>
> AGENTS.md no define una convención de memoria de sesión; este fichero se crea en `docs/checkpoints/` como documento
> auxiliar. Sin commit.

## 1. Estado del repositorio (comprobado al escribir este checkpoint)

- Ruta: `<repo-root>` (repo independiente, sin remoto).
- Rama: `master`. HEAD: `c37a3d0` ("docs: specify generic pipeline infrastructure and propose ADR-040 to ADR-043").
  - `c37a3d0` se creó a petición en la sesión, pero el usuario lo considera **accidental**: es solo documental y **no**
    significa que ADR-040…043 estén aceptados ni autorizados. Contiene versiones **anteriores** de las dos
    especificaciones y de ADR-040…043.
- Working tree: **3 documentos modificados sin commit** (respecto a `c37a3d0`):
  - `docs/DECISIONS.md` — solo el bloque ADR-040…ADR-043;
  - `docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md` — SPEC-PIPE-001;
  - `docs/specifications/ANALYSIS_ENTRY.md` — SPEC-PIPE-002 (cambios de rondas anteriores; fuera del alcance actual).
  - más este checkpoint (sin seguimiento).
- Sin cambios de código ni de tests. Sin push. `PROJECT_STATE.md` y `ROADMAP.md` **no** reflejan todavía ADR-040…043
  (todavía hablan de "ADRs A–D"); no se deben alinear hasta que se acepten.
- **No hacer commit** de los cambios documentales hasta que el usuario decida su estado.

## 2. Contexto arquitectónico mínimo

- Capas: RAW → NORMALIZED → ANALYSIS → RULES → FINDINGS → DIAGNOSIS → RECOMMENDATION → AGENT DECISION (futuro).
- Source ≠ Collection ≠ RawArtifact ≠ Collector ≠ Normalizer ≠ Run. El RAW pertenece a una Collection; un Run es análisis
  sobre Collections ya adquiridas y normalizadas.
- Ciclo SDD: DISCOVER → SPECIFY → VERIFY → DECIDE → AUTHORIZE → IMPLEMENT → TEST → VALIDATE → FREEZE.
- Estados de especificación válidos (AGENTS.md): DRAFT, UNDER_REVIEW, BLOCKED, VERIFIED, AUTHORIZED, IMPLEMENTED,
  VALIDATED, FROZEN. Un PASS de VERIFY **no** acepta ADRs, **no** hace VERIFIED la especificación y **no** autoriza.
- Secuencia de desarrollo decidida: infraestructura genérica (SPEC-PIPE-001, luego SPEC-PIPE-002) → vertical slice del
  crawler nativo → dominio Search/SEO (GSC) → dominio AI Visibility (GEO), independientes. Screaming Frog aparcada.

## 3. Estado documental

| Documento | Estado |
|---|---|
| SPEC-PIPE-001 (`PIPELINE_ACQUISITION_NORMALIZATION.md`, "Contratos genéricos de adquisición y normalización") | UNDER_REVIEW · IMPLEMENTATION: NOT AUTHORIZED |
| ADR-040 — catálogos, `Collection.mode`, contrato de collector | PROPUESTA (PROPOSED) |
| ADR-041 — contrato de normalización por Collection | PROPUESTA (PROPOSED) |
| SPEC-PIPE-002 (`ANALYSIS_ENTRY.md`) | UNDER_REVIEW; fuera del alcance de esta ronda |
| ADR-042, ADR-043 | PROPUESTAS; fuera del alcance de esta ronda |

## 4. Historial de VERIFY de SPEC-PIPE-001 + ADR-040 + ADR-041

1. **Primer VERIFY — FAIL** (sin bloqueos) → RC-1…RC-11. Aplicados, junto con O-1, O-6, O-9.
2. **Segundo VERIFY — FAIL** (sin bloqueos) → RQ-1…RQ-4 + observaciones O-a, O-c, O-d, O-e, O-i. Aplicados. Se añadió
   el invariante **P-19** (formaliza RQ-2). No se abrieron decisiones nuevas.
3. **Tercer VERIFY (final y limitado) — YA EJECUTADO en esta sesión: PASS WITH OBSERVATIONS.** Sin blockers ni required
   changes. Conclusión literal: la documentación está suficientemente verificada para pasar a **DECIDE** sobre ADR-040 y
   ADR-041.
   - **Nota:** la cabecera de SPEC-PIPE-001 y su §11.1 todavía dicen "pendiente de un VERIFY final limitado" porque el
     VERIFY no modifica archivos. Actualizarlo es un cambio documental que requiere autorización.
   - Observaciones del tercer VERIFY (no bloquean; ninguna cambia semántica):
     1. ADR-041 D-B8 dice "la Collection a normalizar"; la especificación usa `collection_id`.
     2. `NormalizationStore` incluye `NormalizationReader`, que ningún paso del driver usa (podría retirarse).
     3. Violar la precondición (Collection `acquiring`/`not_attempted`) es fallo del sistema; no está dicho en la viñeta
        "Precondición".
     4. "Estado de las decisiones" de ADR-041 no menciona RQ-2/RQ-3 tras el segundo VERIFY.
     5. El tipo del parámetro `catalogs` del driver no tiene nombre (se fija en L1/L3).
     6. Líneas largas sin reflujar en la cabecera de la especificación y en ADR-040/041.
     7. Pendientes antiguos no autorizados: O-b (el criterio 11 necesita un modelo de prueba con mapa `unavailable`),
        O-f (ubicación de `DiscardedUnit`), O-g (tipo del error de integridad a nivel de contrato), O-7 ("según el caso"
        en el test `expected exactly one body`, que es `unit_incomplete`), O-j (relación `access_mode` ↔ `mode`).

## 5. Contenido cerrado documentalmente (SPEC-PIPE-001 + ADR-040/041)

- **RQ-1 `NormalizationStore`** (contrato futuro en `protocols`; no existe en código): `RawReader` + `NormalizationReader`
  + `get_collection(collection_id)` (solo lectura) + `put_idempotent` + `put_normalization_index` (idempotente). No es un
  `Repository` genérico. Driver: `run(store, catalogs, collection_id, normalizer)`, con los catálogos cargados
  recibidos explícitamente; no importa `storage`.
- **RQ-2 / P-19:** antes de normalizar, el driver comprueba `normalizer.accepts` == (`source_id`, `capability_id`,
  `mode`) y que el `normalizer_id` del catálogo para capability × modo es `normalizer.id`. Si falla: fallo del sistema,
  excepción, sin objetos ni `NormalizationOutcome`. La comprobación es del driver, no del modelo `Collection`.
- **RQ-3:** la capability referencia el catálogo de importación **solo por id**; la versión la declara el normalizer en
  `catalog_versions` (única declaración autoritativa); el driver compara con el catálogo cargado; discrepancia = fallo del
  sistema sin registro ni objetos. `catalog_versions` solo incluye catálogos que pueden cambiar la salida (no el de
  capabilities); la tabla de mapeo va versionada con el normalizer (no es catálogo).
- **RQ-4 — orden de escritura:** objetos → `put_idempotent`; índices → `put_normalization_index`; `NormalizationOutcome`
  → `put_idempotent`, siempre el último.
- Otros ya cerrados: `Collection.mode` obligatorio, inmutable, en la huella y ∈ `modes[]` de su capability (comprobado
  al crear la Collection); `import_metadata` si y solo si `import_export`, inmutable; `outcome` = `normalized` |
  `rejected` con descartes por unidad (`DiscardReason`: `unit_incomplete`, `unit_ambiguous`, `unit_malformed`,
  `unit_invalid`, `unit_unsupported`); tres clases de fallo (marco / unidad / sistema); `RawReader` se mueve a
  `protocols` en L3; se retira `protocols.Normalizer`.

## 6. Decisiones de contexto que no deben reabrirse

- **Search / GSC:** el slice de la Fase 0 pasa a ser un **dominio de prueba** en `tests/` (fuente `fixture`,
  capabilities/catálogos/propiedades `fixture.`). Ningún catálogo `search.*` de producción. `SearchPerformance` se
  conserva para GSC. `SEARCH.CTR_BELOW_EXPECTED` sale del catálogo de findings de producción en SPEC-PIPE-002 M3 (a la vez
  que la regla). Search real = futura especificación GSC.
- **`MeasurementKind`:** **no existe todavía en código.** SPEC-PIPE-001 L0 lo crea con exactamente los 13 valores de
  COLLECTOR_ARCHITECTURE §7. **OPEN:** si `measurement_kind` pertenece a la capability o a cada salida/propiedad (se
  decide con PSI/CrUX).
- **`mapping_unverified`:** el RAW tiene el dato pero el mapeo al campo canónico no está verificado. Es estado del mapeo
  con consecuencia de no autoridad del campo; **no** es ausencia, **no** es `DataAvailability`, **no** produce
  `Observation`. `unavailable` = no autoritativo, no necesariamente ausente. Nombres `Unavailability`/`unavailable` se
  conservan.
- **`absence_semantics`:** estructura **OPEN**. El crawler nativo no la declara; no declarada **≠** ausencia de sujeto
  (significa que ninguna ausencia de sujeto es interpretable).
- **`Evidence.source_id`:** singular (EV-1…EV-4 en SPEC-PIPE-002): una Evidence que cita una Observation exige
  exactamente una fuente en su provenance; si hay varias, fallo explícito. Multi-source, futuro.

## 7. OPEN FOR PIPE-002 (no tocar durante el trabajo de PIPE-001)

1. SPEC-PIPE-002 M0 vuelve a crear `MeasurementKind` (ya está en PIPE-001 L0).
2. SPEC-PIPE-002 A4.1 presupone `measurement_kind` por capability (sigue OPEN).
3. `RuleContext` presupone una estructura de `absence_semantics` (sigue OPEN).

## 8. Siguiente paso exacto

El tercer VERIFY **ya se ejecutó** (PASS WITH OBSERVATIONS). El siguiente paso es:

1. comprobar este checkpoint contra `git status` / `git log` y los documentos;
2. **DECIDE** sobre ADR-040 y ADR-041 (decisión del usuario). Si se aceptan: aplicar sus notas de enmienda a las ADR
   aceptadas afectadas (ADR-034 C-C e `IMMUTABLE_FIELDS`, ADR-027 sobre `SourceType`, ADR-036 D-1d e I-13, ADR-039) y
   marcar SPEC-PIPE-001 como VERIFIED — solo con autorización documental;
3. opcional antes o durante DECIDE: una ronda documental mínima para las observaciones 1–6 del tercer VERIFY y la
   cabecera de SPEC-PIPE-001 (requiere autorización);
4. **AUTHORIZE** separado para SPEC-PIPE-001 L0–L5;
5. IMPLEMENT → TEST → VALIDATE → FREEZE (alinear `PROJECT_STATE.md` y `ROADMAP.md` en FREEZE).

Si el usuario prefiere repetir el VERIFY, debe ser limitado a SPEC-PIPE-001 ↔ ADR-040 ↔ ADR-041 y sin modificar
archivos.

## 9. Qué no hacer

- Implementar código antes de AUTHORIZE; cambiar estados sin decisión del usuario.
- Tocar SPEC-PIPE-002 / ADR-042 / ADR-043 durante el trabajo de PIPE-001.
- Resolver `measurement_kind`, representación de ausencia / tipo de valor / cardinalidad, estructura de
  `absence_semantics`, `access_mode` ↔ `mode`, `DiscardedUnit`, tipo de `IntegrityError`, `SourceType`, desempate de
  cuerpos idénticos.
- Abrir GSC o GEO; reabrir Screaming Frog; crear un catálogo `search.*` de producción.
- Actualizar `PROJECT_STATE.md` / `ROADMAP.md` como si ADR-040/041 estuvieran aceptados.
- Hacer commit o push sin indicación expresa.

## 10. Pendientes fuera de esta línea de trabajo (sin cambios)

- Copias locales del propietario fuera del repositorio (rutas omitidas en la versión pública).
