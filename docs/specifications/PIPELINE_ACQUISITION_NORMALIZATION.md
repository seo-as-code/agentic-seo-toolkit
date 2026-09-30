---
STATUS: SPECIFIED — decisiones cerradas; pendiente de aceptar ADR-040 y ADR-041 (PROPUESTAS)
TYPE: SPECIFICATION
DOMAIN: PIPELINE_INFRASTRUCTURE
IMPLEMENTATION: NOT AUTHORIZED
SPEC_ID: SPEC-PIPE-001
ROADMAP: 1B.4 (Source / Capability Catalog + Collector and Normalizer Contracts) + implementation of ADR-039
RELATED: SPEC-PIPE-002 (analysis entry) — specified jointly; implemented after this one
DECISIONS: ADR-025, ADR-026, ADR-027, ADR-028, ADR-033, ADR-034, ADR-035, ADR-036, ADR-037, ADR-038 (+A1), ADR-039; proposed ADR-040, ADR-041
LAST_REVIEWED: 2026-09-30
---

# SPEC-PIPE-001 — Contratos genéricos de adquisición y normalización

> **Estado: SPECIFIED.** Todas las decisiones abiertas de esta especificación (OD-P1…OD-P7, N1, N4, N5) están
> decididas por el usuario (DECIDE, 2026-09-30) y recogidas en dos ADRs **propuestos**: ADR-040 (catálogos y collector)
> y ADR-041 (contrato de normalización). Pasa a VERIFIED cuando ambos se acepten. **No se implementa nada** hasta
> VERIFIED + AUTHORIZED (AGENTS.md §2–§3).
>
> Infraestructura genérica, compartida por todas las fuentes. No define ninguna fuente concreta, ningún modelo de
> dominio nuevo ni ninguna lógica de análisis. Se especifica **junto con** SPEC-PIPE-002: `NormalizationOutcome` lo
> produce esta especificación y lo consume la otra.

Etiquetas (AGENTS.md §15): [F] decisión o documento aceptado · [O] observado en el código · [I] inferencia ·
[H] hipótesis · [VR] requiere verificación · [R] recomendación · [D] decidido por el usuario, pendiente de ADR aceptado.

## 1. Problema

La cadena `Source → Collection → RawArtifact → Normalizer → NormalizationOutcome` existe solo en parte y con contratos
específicos de una fuente:

- [O] `protocols.Normalizer.normalize(artifact: RawArtifact) -> list[T]` trabaja **archivo a archivo** y no declara
  identidad ni versión (las implementaciones sí tienen `id` y `version`: `normalizers.gsc_csv`,
  `normalizers.http_exchange`).
- [O] La normalización del crawl usa su propia frontera (`normalize_collection`, ADR-036 D-1d) que escribe objeto a
  objeto con `put_idempotent` y **no deja registro** del resultado; un fallo intermedio deja escrituras parciales.
- [O] Cualquier defecto de una sola unidad aborta **toda** la Collection: `resolve_exchanges` lanza
  `ExchangeIntegrityError` ante un cuerpo sin sobre, y el crawler escribe el cuerpo **antes** que el sobre
  (`native_crawler.py`, `_store`), así que un crawl interrumpido entre las dos escrituras no se puede normalizar.
- [O] No existen los catálogos de fuentes y capacidades (ADR-027): las capabilities del crawler nativo son constantes
  del collector (nota de ADR-035).
- [O] `Collection` no tiene `mode` ni `import_metadata` (diferidos en ADR-034); ninguna fuente `import_export` puede
  integrarse sin inventar estructura.
- [F] ADR-039 decidió `NormalizationOutcome` y `mapping_unverified`, pero exige un contrato de normalización **por
  Collection** con identidad y versión, que D-1d reservó para la 1B.4.

## 2. Alcance

**Incluido (genérico, todas las fuentes):**

1. catálogos versionados de fuentes y capabilities (ADR-027), con selección de normalizer (N4) y versión (N5);
2. `Collection.mode` (obligatorio, inmutable, dentro de la huella) y activación de `Collection.import_metadata`
   (ADR-038 A1);
3. generalización del contrato de collector (ADR-035 K-1) y una tarea de importación de ficheros genérica;
4. contrato de normalización **por Collection**: definición, clases de fallo, descartes por unidad (N1);
5. implementación de ADR-039: `NormalizationOutcome` (ampliado con digests y descartes) y el nivel `mapping_unverified`;
6. concepto genérico de tabla de mapeo (campo canónico → `mapped` | `unverified` | `not_supported`);
7. consultas e índices internos de storage necesarios para lo anterior;
8. transporte de fixtures y tests de contrato genéricos (COLLECTOR_ARCHITECTURE §12).

**Excluido:**

- cualquier fuente nueva: GSC, GEO, GA4, CrUX y Screaming Frog **no** se implementan (GSC solo es un caso de referencia
  conceptual, §10);
- modelos de dominio nuevos (`SearchPerformance` y `AIVisibilityObservation` no cambian);
- análisis, `Observation`, `DataAvailability`, Run (→ SPEC-PIPE-002);
- APIs, credenciales, rendering, almacenamiento columnar (ADR-032 diferida).

## 3. Estado actual [O] y resultado

| Pieza | Hoy | Tras esta especificación |
|---|---|---|
| Source | entidad `Source` (id slug, `source_type`, `metadata`) | + `SourceDescriptor` en `catalog/sources.yaml`; `SourceType` congelado |
| Capability | string `capability_id` sin catálogo | + `CapabilityDescriptor` en `catalog/capabilities.yaml` (con normalizer por modo) |
| Collector | `AcquisitionTask.acquire` + `RawSink` + `AcquisitionRunner` (ADR-035 K-1); `protocols.Collector` | contrato declarado por catálogo; tarea genérica de importación |
| Collection | sin `mode` ni `import_metadata`; huella = `source_id + capability_id + request` | `mode` obligatorio, inmutable y en la huella; `import_metadata` (ADR-038 A1) |
| Normalizer | por raw (`protocols.Normalizer`); crawl con frontera propia | **solo** por Collection (`protocols.CollectionNormalizer`), puro; driver genérico |
| Fallo de una unidad | aborta la Collection | la unidad se descarta y se cuenta |
| Resultado de normalización | inexistente | `NormalizationOutcome` (ADR-039 + ADR-041) |
| Ausencia en normalizados | `not_supported`, `not_available` + motivo | + `mapping_unverified` (ADR-039) |

## 4. Contratos

### C1 — `SourceDescriptor` (`catalog/sources.yaml`)

- Campos (COLLECTOR_ARCHITECTURE §3): `id` (= `Source.id`, slug), `vendor`, `access_mode` (`api` | `export` |
  `crawl` | `manual` | `scrape`), `auth` (`oauth` | `service_account` | `api_key` | `none`), `cost_model`,
  `terms_notes`, `capabilities[]`.
- Estático; no es una entidad de storage (ADR-027). Los tipos del descriptor viven en `catalog` junto al cargador,
  con el mismo patrón que `finding_codes.yaml` [O].
- **Versión (N5):** cada fichero de catálogo declara un campo `version` explícito. Un Run fija esas versiones
  (SPEC-PIPE-002 A1). `code_version` no sustituye a esta versión.
- **`SourceType` (OD-P1):** el enum queda **congelado**: no se amplía ni se usa para decidir nada nuevo. La autoridad
  sobre qué es una fuente es el catálogo. Su retirada es una limpieza posterior, fuera de esta especificación.
  `protocols.Collector.source_type` y `Source.source_type` siguen existiendo sin cambios.

### C2 — `CapabilityDescriptor` (`catalog/capabilities.yaml`)

- Campos: `id` (p. ej. `crawl.page_inventory`, `search.performance`), `measurement_kind` (COLLECTOR_ARCHITECTURE §7),
  `canonical_models[]`, `subject_kind` (`url` | `query` | `domain` | `entity` | `location` | `prompt`),
  `absence_semantics` (obligatorio: qué significa "no hay fila"; lo consume el análisis, SPEC-PIPE-002 A7), `modes[]`.
- **Selección de normalizer (N4):** por cada modo admitido, el `normalizer_id` que interpreta esa combinación
  (capability × modo). La **versión** es la del código del normalizer; el Run fija la versión concreta al fijar
  `NormalizationOutcome` (su identidad incluye la versión). Nunca se elige un normalizer de forma implícita.
- Para capabilities en `import_export`: referencia al **catálogo de importación** de la fuente (id y versión) y a sus
  **esquemas de export verificados**. El contenido concreto de cada catálogo es de la especificación de la fuente.

### C3 — `Collection.mode` (OD-P2a, OD-P2b)

- `pull_api` | `import_export` | `crawl` | `manual_entry` (COLLECTOR_ARCHITECTURE §4.4).
- **Obligatorio** al crear la Collection e **inmutable**: entra en `IMMUTABLE_FIELDS` (ADR-034).
- **Forma parte de la huella:** `request_fingerprint` = sha256 del JSON canónico de
  `source_id + capability_id + mode + request` (enmienda ADR-034 C-C). La separación entre modos es así estructural y no
  depende de cómo cada fuente diseñe su `request`.
- Coste hoy: nulo en datos (no hay Collections guardadas en ningún store); los tests que
  construyen `Collection(` y el crawler nativo (`mode = crawl`) se actualizan.

### C4 — `Collection.import_metadata` (genérico)

Estructura de ADR-038 A1: `ImportMetadataEnvelope` (`catalog` con versión, `declared_by`, `notes`, `entries`),
entradas `known` | `unknown` | `not_applicable`, `basis` `declared` | `artifact_verified`. Solo si
`mode = import_export`. Inmutable entre revisiones (una corrección = Collection nueva con los mismos bytes).

- **Validación estructural** (modelo, al crear la Collection): forma del sobre y de cada entrada. Un sobre
  estructuralmente inválido **no crea** la Collection (ADR-039).
- **Conformidad con el catálogo de la fuente** (campos obligatorios, valores conocidos obligatorios): se decide en la
  **normalización** y, si falla, es un fallo del marco → `rejected` (ADR-039, C6).

### C5 — Contrato de collector y campos diferidos

Se conserva ADR-035 K-1 (`AcquisitionTask`, `RawSink`, `AcquisitionRunner`, ciclo de vida, cobertura). La
generalización es **aditiva**:

- cada collector declara `source_id`, las `capability_id` que cubre y el `mode`; deben existir en los catálogos;
- **tarea genérica de importación de ficheros** (`import_export`): ingiere 1..N ficheros como RawArtifacts de una
  Collection con su `import_metadata`, sin interpretar su contenido. Los fallos de **ingesta** (fichero ilegible,
  vacío) son resultados de adquisición; la interpretación **no** es responsabilidad del collector (ADR-039,
  `pipeline-layers`).

**Campos diferidos de `Collection` (OD-P6):**

- **`source_version` (P6a): no se crea el campo genérico.** Regla de ubicación por modo:
  - `import_export` → entrada del `import_metadata` (la versión de la herramienta no es derivable del fichero);
  - `pull_api` → dentro de `request` (y por tanto de la huella);
  - `crawl` → `producer_version` del paso de provenance de cada raw (`AcquisitionRunner`).
- **`data_period` (P6b): no se crea el campo.** El periodo de los datos se deriva: en exports, de las fechas del
  propio fichero reflejadas en los objetos normalizados; en APIs, del rango del `request`; en el crawl, del momento de
  adquisición. Principio de ADR-038 A1 ("lo derivable no se declara"). Si una fuente futura no permitiera derivarlo,
  añadirlo sería un cambio aditivo. La especificación de GSC lo comprobará [VR].

### C6 — Contrato de normalización por Collection (N1, OD-P3, OD-P5)

**Definición.** Normalizar una Collection es aplicar una función **determinista y total**:

```text
f(normalizer_id, normalizer_version, versión del catálogo, conjunto sellado de raws de una Collection terminal,
  import_metadata si lo hay)
  → (objetos normalizados, exactamente un NormalizationOutcome)
```

La **unidad de interpretación** la declara cada normalizer: en el crawler nativo, un intercambio HTTP (sobre + cuerpo);
en un import, una fila o el fichero entero si es indivisible.

**Clases de fallo (N1):**

| Clase | Definición | Ejemplos | Resultado |
|---|---|---|---|
| **Marco** | no se puede establecer qué son las unidades | esquema de export no reconocido, columnas exigidas ausentes, `import_metadata` no conforme con el catálogo | `rejected`, sin objetos (ADR-039) |
| **Unidad** | el marco es válido; una unidad está defectuosa | cuerpo sin sobre tras una interrupción, sobre sin campos, URL no http, fila que viola el modelo | la unidad se **descarta**, se cuenta por motivo y se sigue |
| **Sistema** | fallo nuestro, no de los datos | hash de un raw que no coincide al leerlo, error de E/S, raw de otra fuente en la Collection, bug | excepción; **ningún** `NormalizationOutcome` |

**No es un fallo:** un defecto de lo que **envió la fuente** (404, 5xx, cuerpo vacío, no decodificable, truncado) es un
**dato** y se representa en los objetos (ADR-035 K-3, ADR-036 I-5 y D-1j). Nunca se descarta.

`DiscardReason` (conjunto cerrado):

| Código | Significado |
|---|---|
| `unit_incomplete` | falta una parte de la unidad (p. ej. cuerpo sin sobre o sobre sin cuerpo) |
| `unit_malformed` | la unidad no se puede leer (JSON inválido, metadatos ausentes o desconocidos) |
| `unit_invalid` | la unidad se lee pero viola las restricciones del modelo normalizado |
| `unit_unsupported` | la unidad está en una versión o forma que este normalizer no interpreta |

**Contrato:**

```text
protocols.CollectionNormalizer (puro, sin escrituras):
  id: str                      # p. ej. "normalizers.http_exchange"
  version: str                 # semver; forma parte de la identidad determinista (ADR-037)
  accepts: (source_id, capability_id, mode)
  normalize(collection, raws: RawReader) -> NormalizationResult

NormalizationResult (transitorio, no persistido):
  outcome: normalized | rejected
  objects: list[EntityModel]            # vacío si rejected
  discarded: list[DiscardedUnit]        # (raw_artifact_ids, locator, reason); vacío si rejected
  reason_codes: list[str]               # obligatorio si rejected; vacío si normalized
  details: dict                         # solo nombres, huellas y códigos (DATA_GOVERNANCE.md)

NormalizationDriver (genérico, en `normalizers`; el único que escribe):
  run(store, collection_id, normalizer) -> NormalizationOutcome
    1. precondición (OD-P3): la Collection está en un estado terminal distinto de `not_attempted`
    2. result = normalizer.normalize(...)
    3. persiste cada objeto con put_idempotent
    4. persiste el índice interno de objetos y de unidades descartadas (C9)
    5. persiste el NormalizationOutcome con put_idempotent  ← siempre el último
```

- **Precondición (OD-P3):** se normaliza **cualquier estado terminal salvo `not_attempted`** (`complete`, `partial`,
  `failed`), también con cero raws; **nunca** `requested` ni `acquiring`. En un estado terminal el conjunto de raws está
  sellado (ADR-034), lo que garantiza el determinismo aunque la identidad del registro no incluya los raws.
  `not_attempted` no produce registro (no hubo adquisición). Juzgar la calidad de una Collection `partial` o `failed` es
  del análisis, que recibe su estado (SPEC-PIPE-002 A7), no del normalizer.
- **Sin umbral en el normalizer:** "demasiados descartes" es un juicio del análisis y del informe. Si se descartan
  **todas** las unidades, el resultado sigue siendo `normalized` con cero objetos y n descartes: es un diagnóstico
  distinto de `rejected` ("crawl corrupto" frente a "fichero equivocado").
- **Protocolo por raw (OD-P5):** `protocols.Normalizer` se **retira**. El único contrato público de normalización es
  `CollectionNormalizer`; un normalizer puede tener ayudas privadas por raw o por unidad.
- **Capas (import-linter):** el contrato vive en `protocols`; el driver en `normalizers`, dependiendo de un `Protocol`
  de lectura/escritura (sin importar `storage`), como hoy `normalize_collection`. No se añade capa.

### C7 — `NormalizationOutcome` (ADR-039 + ADR-041)

| Campo | Regla |
|---|---|
| `id` | determinista: función de (`collection_id`, `normalizer_id`, `normalizer_version`) |
| `collection_id`, `normalizer_id`, `normalizer_version` | obligatorios |
| `outcome` | `normalized` \| `rejected` (sin tercer estado) |
| `object_counts` | por tipo de modelo; cero es válido; vacío si `rejected` |
| `discarded_units` | `dict[DiscardReason, int]`; vacío o ceros si no hay descartes; vacío si `rejected` |
| `objects_digest` | sha256 de los ids ordenados de todos los objetos emitidos; permite verificar lo que se lee sin listar ids |
| `inputs_digest` | sha256 de los `raw_hash` ordenados de **todos** los raws cubiertos, incluidos los de unidades descartadas |
| `reason_codes` | conjunto cerrado por catálogo y versión; obligatorio si `rejected`; vacío si `normalized` |
| `details` | solo nombres de cabecera, huellas y códigos; nunca valores de datos |
| `provenance` | de adquisición: `run_id = None`, `collection_ids`, `raw_artifact_ids` cubiertos, un `TransformationStep` determinista (I-12) con, en imports, la huella del sobre de `import_metadata`, la versión del catálogo y la huella de cabeceras |

- Solo revisión 1. **No** lista los ids de los objetos (OD-P4): el crawl puede producir miles; la lista la mantiene el
  índice interno del storage (C9) y se comprueba con `objects_digest`.
- La lista de unidades descartadas tampoco está en el modelo: la guarda el índice interno (C9). El modelo lleva los
  recuentos, que son autoritativos.

### C8 — Tabla de mapeo y `mapping_unverified` (ADR-039)

- Por normalizer y esquema de entrada: cada campo canónico que el normalizer puede poblar está en exactamente uno de
  `mapped` | `unverified` | `not_supported`. Está versionada con el normalizer.
- `unverified` → el campo va en `unavailable` como `mapping_unverified`, con valor vacío y sin motivo; el RAW conserva
  el dato. `FieldUnavailability` rechaza cualquier valor en un campo `mapping_unverified`.
- Solo un cambio de especificación o de ADR pasa un campo a `mapped`, con versión nueva del normalizer.
- El crawler nativo no tiene campos `unverified` (su extracción está definida en código y probada, ADR-036).
- Cómo se traduce `mapping_unverified` en el análisis sigue **abierto** (SPEC-PIPE-002, OD-A3).

### C9 — Storage (OD-P7)

Operaciones nuevas mínimas (`put` y `put_idempotent` no cambian):

- obtener el `NormalizationOutcome` de (collection, normalizer, versión) por id determinista;
- listar los `NormalizationOutcome` de una Collection;
- recuperar los objetos producidos por una normalización mediante un **índice interno por registro** (ids de objetos) y
  verificarlos contra `objects_digest`;
- recuperar la lista de unidades descartadas de una normalización (índice interno: `raw_artifact_ids`, localizador,
  motivo; sin valores de datos).

Los índices son un detalle de implementación de `FilesystemRepository` (no cambian modelos); se escriben antes del
registro (C6, paso 4) y son idempotentes. Revisar con ADR-032 si cambia el almacenamiento.

### C10 — Comportamiento del crawler nativo (N1)

| Situación | Hoy [O] | Tras esta especificación |
|---|---|---|
| Cuerpo sin sobre, o sobre sin cuerpo | `ExchangeIntegrityError`, aborta | descarte `unit_incomplete` |
| `http_role` desconocido o metadatos ausentes | aborta | descarte `unit_malformed` |
| Sobre con JSON inválido o sin campos obligatorios | excepción no capturada (`KeyError`/`JSONDecodeError`) | descarte `unit_malformed` |
| Versión de sobre desconocida | aborta | descarte `unit_unsupported` |
| URL pedida no http(s), o el sobre no describe su cuerpo | aborta | descarte `unit_invalid` |
| Varios cuerpos candidatos para un sobre | aborta | descarte `unit_incomplete` de los sobres afectados (el desempate determinista de cuerpos idénticos sigue **abierto**, §8) |
| Raw de otra fuente en la Collection | aborta | **fallo del sistema** (viola un invariante del storage): excepción |
| Hash o tamaño de un raw que no coincide al leerlo | excepción de storage | fallo del sistema: excepción |
| 404/5xx, cuerpo vacío, no decodificable, truncado | dato | dato (sin cambios) |

La regla de emparejamiento de ADR-036 I-13 **no cambia**; cambia su consecuencia (enmienda propuesta en ADR-041).

## 5. Invariantes

- **P-1** Source ≠ Collection ≠ RawArtifact ≠ Collector ≠ Normalizer (AGENTS.md §10).
- **P-2** Un collector no interpreta el contenido; un normalizer no adquiere ni escribe (solo el driver escribe).
- **P-3** `Collection` no cambia por la normalización: ni estado, ni revisiones (ADR-034, ADR-039 I-A).
- **P-4** Todo objeto normalizado persistido pertenece a una normalización con `NormalizationOutcome`; objetos sin
  registro = normalización incompleta, no consumible (ADR-039 I-H).
- **P-5** Normalización determinista: mismos raws + `import_metadata` + normalizer y versión + versión de catálogo →
  mismos objetos, mismos descartes y mismo registro (ADR-036 I-12, ADR-039 I-C).
- **P-6** Un rechazo no produce objetos de evidencia ni descartes (ADR-039 I-B).
- **P-7** Un campo fuera de `unavailable` es autoritativo; dentro, no autoritativo por uno de tres motivos (ADR-039).
- **P-8** Catálogos estáticos y versionados; añadir una fuente = añadir entradas de catálogo, no valores de enum
  (ADR-027). `SourceType` no se amplía.
- **P-9** Ningún dato de cliente en catálogos, registros, índices de descartes, fixtures ni tests (DATA_GOVERNANCE.md).
- **P-10** Ninguna pieza de esta especificación contiene semántica de dominio de una fuente concreta.
- **P-11** `rejected` solo por fallos del marco; un fallo de unidad nunca rechaza la Collection.
- **P-12** Un defecto de lo que envió la fuente es un dato, nunca un descarte.
- **P-13** Un fallo del sistema no escribe `NormalizationOutcome` ni se convierte en descarte.
- **P-14** Solo se normalizan Collections terminales distintas de `not_attempted`.
- **P-15** `mode` es inmutable y forma parte de la huella de la Collection.
- **P-16** Si `discarded_units` > 0, sobre esa Collection no se puede concluir la ausencia de un sujeto
  (consumido en SPEC-PIPE-002 A5, invariante O-4).

## 6. Dependencias

- **Requiere:** ADR-039 (aceptada), ADR-038 A1 (estructura aceptada), ADR-027 (diseño aceptado); ADR-040 y ADR-041
  (propuestos).
- **Lo necesita:** SPEC-PIPE-002 (el Run fija `NormalizationOutcome`), el vertical slice del crawler nativo, y toda
  fuente futura (GSC, GEO, GA4, CrUX, Screaming Frog).

## 7. ADRs

| ADR | Estado | Contenido | Enmienda o implementa |
|---|---|---|---|
| **ADR-040** — Catálogos de fuentes y capabilities, `Collection.mode` y contrato de collector | PROPUESTA | C1, C2, C3, C5 (OD-P1, P2a, P2b, P6a, P6b, N4, N5) | implementa ADR-027; enmienda ADR-034 C-C (huella) e `IMMUTABLE_FIELDS`; concreta la consecuencia de ADR-027 sobre `SourceType`; generaliza ADR-035 K-1 de forma aditiva |
| **ADR-041** — Contrato de normalización por Collection | PROPUESTA | C4 (reparto), C6, C7, C8, C9, C10 (OD-P3, P4, P5, P7, N1) | implementa ADR-039 y ADR-038 A1; amplía ADR-039 (digests, `discarded_units`); sustituye ADR-036 D-1d; enmienda ADR-036 I-13 |

## 8. Decisiones

| Id | Decisión [D] | ADR |
|---|---|---|
| OD-P1 | `SourceType` congelado; el catálogo es la autoridad; retirada posterior | 040 |
| OD-P2a | `mode` obligatorio e inmutable (`IMMUTABLE_FIELDS`) | 040 |
| OD-P2b | `mode` dentro de `request_fingerprint` | 040 |
| OD-P3 | se normaliza todo estado terminal salvo `not_attempted`, también con cero raws | 041 |
| OD-P4 | recuentos + `objects_digest` + `inputs_digest` + descartes; sin lista de ids en el modelo | 041 |
| OD-P5 | se retira `protocols.Normalizer`; solo `CollectionNormalizer` | 041 |
| OD-P6a | sin `source_version` genérico; regla de ubicación por modo | 040 |
| OD-P6b | sin `data_period`; el periodo se deriva (principio; GSC lo comprobará) | 040 |
| OD-P7 | índices internos del storage verificados con digests | 041 |
| N1 | `normalized` \| `rejected`; descartes por unidad con `DiscardReason`; tres clases de fallo | 041 |
| N4 | el catálogo declara el normalizer por capability × modo | 040 |
| N5 | `version` explícita en cada catálogo | 040 |

**Siguen abiertas (no bloquean):**

- desempate determinista de cuerpos idénticos en I-13 [VR: comprobar si el crawler puede producir el caso];
- representación de `mapping_unverified` en el análisis (SPEC-PIPE-002, OD-A3);
- retirada definitiva de `SourceType`;
- Screaming Frog (aparcada; B-4, B-5, B-6 y PD-4 sin cambios).

## 9. Plan de implementación por capas (cuando se autorice)

Cada capa termina con pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones ni reducir el alcance de los
tests.

| Capa | Contenido | Depende de |
|---|---|---|
| L0 | modelos y enums: `Collection.mode` (inmutable, en la huella) e `import_metadata`; `NormalizationOutcome`; `DiscardReason`; `mapping_unverified` y validación de `FieldUnavailability`; schemas; actualización de los tests que construyen `Collection` | ADR-040, ADR-041 aceptados |
| L1 | catálogos YAML versionados + tipos + cargador + validación (entradas del crawler nativo; normalizer por modo) | L0 |
| L2 | contrato de collector declarado por catálogo (aditivo); tarea genérica de importación; transporte de fixtures | L1 |
| L3 | `protocols.CollectionNormalizer` (se retira `protocols.Normalizer`) + `NormalizationDriver`; migración de `HttpExchangeNormalizer` (descartes, C10) y de `GscCsvNormalizer` (columnas ausentes → `rejected`; fila inválida → `unit_invalid`) | L0, L2 |
| L4 | consultas e índices internos de storage (C9) | L3 |
| L5 | tests de contrato genéricos (T-01…T-12 aplicables) y migración del vertical slice de la Fase 0 al driver | L1–L4 |

Nada de SPEC-PIPE-002 se implementa antes de L5.

**Tests que cambian de comportamiento (no se eliminan):** los cuatro casos de `tests/test_crawl_normalization.py` que hoy
esperan `ExchangeIntegrityError` (`expected exactly one body`, `bodies without an envelope`, `unknown http_role`,
`does not describe body`) pasan a comprobar el descarte con su motivo y el resto de la Collection normalizada. La
cobertura se mantiene o aumenta.

## 10. GSC como caso de referencia conceptual (no se implementa)

| Paso | Contrato | Resultado |
|---|---|---|
| Fuente | C1 | `gsc`: `access_mode` `export` (y `api` en el futuro) |
| Capability | C2 | `search.performance`: `measurement_kind` `search_reported`, modelo `SearchPerformance`, `subject_kind` query/url, `absence_semantics` "sin fila ≠ 0" (COLLECTOR_ARCHITECTURE §6.3), normalizer por modo |
| Collection | C3, C4 | `mode = import_export` (en la huella); catálogo de importación de GSC con el contexto no derivable del fichero |
| Ingesta | C5 | la tarea genérica ingiere 1..N ficheros del export como raws de una Collection |
| Normalización | C6–C8 | esquema no identificado → `rejected`; fila inválida → descarte `unit_invalid`; resto → `SearchPerformance` |

Hallazgos [I], sin afirmar detalles del export no verificados:

1. **La normalización por Collection es necesaria:** un export puede constar de varios ficheros relacionados [VR].
2. **El reparto declarado/derivado de ADR-038 A1 es suficiente** [VR: contenido exacto del export].
3. **`absence_semantics` en el catálogo es imprescindible:** "sin fila" en GSC no es cero (T-08).
4. **El periodo de los datos se deriva** del fichero y viaja en los objetos (OD-P6b) [VR: que el export lo contenga].
5. **Truncado del export desconocido:** mismo patrón que ADR-038 (en `import_metadata`, nunca inferido).
6. **Descartes:** una fila que viola `SearchPerformance` (p. ej. `clicks > impressions`) se descarta y se cuenta; ya no
   invalida el fichero entero.

## 11. Criterios de verificación

**Para pasar de SPECIFIED a VERIFIED:**

1. ADR-040 y ADR-041 aceptados;
2. sin contradicciones con ADR-025…ADR-039 ni con SPEC-PIPE-002 (registro de VERIFY del 2026-09-30: las
   contradicciones detectadas están resueltas por enmiendas explícitas en los ADRs propuestos);
3. la interfaz `NormalizationOutcome` aceptada también desde SPEC-PIPE-002.

**Criterios de aceptación de la implementación futura:**

1. catálogos válidos, versionados y cargados; un `source_id`, `capability_id` o normalizer fuera de catálogo se
   rechaza;
2. `mode` obligatorio; cambiarlo en una revisión → `LifecycleError`; misma petición con distinto `mode` → huella
   distinta;
3. un import genérico ingiere ficheros sin interpretarlos; los fallos de ingesta son resultados de adquisición;
4. la normalización del crawler nativo produce los mismos objetos que hoy (regresión) **y** un registro `normalized`
   con recuentos, digests y cero descartes;
5. un crawl sintético con un cuerpo huérfano produce un registro `normalized` con `unit_incomplete = 1` y el resto de
   los objetos;
6. repetir una normalización es un no-op (objetos, índices y registro); salida distinta con la misma versión →
   `IdempotencyConflictError`;
7. un fallo del sistema a mitad de normalización no deja registro, y los objetos sin registro no se consideran
   completos;
8. un rechazo sintético (cabeceras de `example.com`) produce cero objetos, cero descartes, un registro `rejected` y la
   Collection sin cambios;
9. una Collection `acquiring` o `not_attempted` no se normaliza; una `failed` o `complete` con cero raws produce
   `normalized` con cero objetos;
10. `objects_digest` coincide con los objetos recuperados por el índice;
11. `FieldUnavailability(mapping_unverified)` con valor → error de validación;
12. el vertical slice de la Fase 0 sigue pasando tras la migración;
13. pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones.

## 12. Riesgos de retrabajo

| Riesgo | Mitigación |
|---|---|
| Diseñar `NormalizationOutcome` sin conocer al consumidor | especificación conjunta con SPEC-PIPE-002; `objects_digest` y descartes pensados para A2 y A5 |
| Catálogo de capabilities sin lo que necesita el análisis | `absence_semantics` obligatorio en C2 |
| Contrato de importación que no sirva a la primera fuente real | GSC como caso de referencia en papel (§10) |
| Cambiar la fórmula de la huella con datos guardados | se cambia ahora, sin datos que migrar |
| Descartes silenciosos que oculten un fallo sistemático | recuentos autoritativos en el modelo, índice consultable, limitación obligatoria en el análisis (SPEC-PIPE-002 A6) y bloqueo de ausencias (P-16) |
| Consultas lentas con JSONL | índices internos (C9); revisar con ADR-032 |
| Migración de los normalizers y del vertical slice de la Fase 0 | capas L3/L5 explícitas, con tests de regresión |
