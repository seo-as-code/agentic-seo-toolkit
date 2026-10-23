---
STATUS: VERIFIED
TYPE: SPECIFICATION
DOMAIN: PIPELINE_INFRASTRUCTURE
IMPLEMENTATION: AUTHORIZED
SPEC_ID: SPEC-PIPE-001
ROADMAP: 1B.4 (Source / Capability Catalog + Collector and Normalizer Contracts) + implementation of ADR-039
RELATED: SPEC-PIPE-002 (analysis entry) — specified jointly; implemented after this one is VALIDATED
DECISIONS: ADR-025, ADR-026, ADR-027, ADR-028, ADR-033, ADR-034, ADR-035, ADR-036, ADR-037, ADR-038 (+A1), ADR-039; ADR-040, ADR-041 (accepted 2026-10-04)
LAST_REVIEWED: 2026-10-04
---

# SPEC-PIPE-001 — Contratos genéricos de adquisición y normalización

> **Estado: VERIFIED** (DECIDE del usuario, 2026-10-04). **Implementación: AUTHORIZED** (AUTHORIZE del usuario,
> 2026-10-04), por capas L0–L5 con gates intermedios (§9). L0 IMPLEMENTED y VALIDATED (2026-10-22); L1–L5 pendientes.
> Las decisiones de esta especificación las ha tomado el usuario en DECIDE (2026-09-30) y
> están recogidas en ADR-040 (catálogos y collector) y ADR-041 (contrato de normalización), **ACEPTADAS el
> 2026-10-04**. **Primer VERIFY (2026-09-30): FAIL** sin bloqueos (RC-1…RC-11, aplicados). **Segundo VERIFY
> (2026-09-30): FAIL** sin bloqueos (RQ-1…RQ-4 y O-a, O-c, O-d, O-e, O-i, aplicados). **VERIFY final limitado
> (2026-09-30): PASS WITH OBSERVATIONS**, sin blockers ni required changes; sus observaciones menores 1–6 se
> aplicaron el 2026-10-04 sin cambio de diseño. **DECIDE (2026-10-04): ADR-040 y ADR-041
> aceptadas.** Las condiciones 3, 4 y 5 de §11 se reformularon el 2026-10-04 para eliminar la dependencia circular
> con SPEC-PIPE-002; el **VERIFY final de §11 (2026-10-04) dio PASS** sin blockers ni required changes. **DECIDE
> (2026-10-04): SPEC-PIPE-001 → VERIFIED.** **AUTHORIZE (2026-10-04): implementación autorizada** según §9.
>
> Infraestructura genérica, compartida por todas las fuentes. No define ninguna fuente concreta, ningún modelo de
> dominio nuevo ni ninguna lógica de análisis. Se especifica **junto con** SPEC-PIPE-002: `NormalizationOutcome` lo
> produce esta especificación y lo consume la otra.

Etiquetas (AGENTS.md §15): [F] hecho documentado · [O] observado · [I] inferencia · [H] hipótesis ·
[VR] requiere verificación · [R] recomendación.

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
- [O] `Collection` no tiene `mode` ni `import_metadata` (diferidos en ADR-034).
- [O] El vertical slice de la Fase 0 (CSV sintético con formato de GSC → `SearchPerformance` → CTR → finding) vive en
  código de producción: meterlo en los contratos nuevos exigiría semántica de Search en los catálogos de producción
  antes de que exista la fuente GSC.
- [F] ADR-039 decidió `NormalizationOutcome` y `mapping_unverified`, pero exige un contrato de normalización **por
  Collection** con identidad y versión, que D-1d reservó para la 1B.4.

## 2. Alcance

**Incluido (genérico, todas las fuentes):**

1. catálogos versionados de fuentes y capabilities (ADR-027), con selección de normalizer y versión de catálogo;
2. `Collection.mode` (obligatorio, inmutable, dentro de la huella) y `Collection.import_metadata` (obligatorio si y solo
   si `mode = import_export`; ADR-038 A1);
3. generalización del contrato de collector (ADR-035 K-1) y una tarea de importación de ficheros genérica;
4. contrato de normalización **por Collection**: definición, clases de fallo, descartes por unidad;
5. implementación de ADR-039: `NormalizationOutcome` (ampliado) y el nivel `mapping_unverified`;
6. tabla de mapeo genérica en dos niveles y registro de `unverified_fields`;
7. contrato de lectura e índices internos de storage;
8. transporte de fixtures, tests de contrato genéricos (COLLECTOR_ARCHITECTURE §12) y **un dominio de prueba** que
   sustituye al vertical slice de la Fase 0 como prueba de extremo a extremo (§10).

**Excluido:**

- cualquier fuente nueva: GSC, GEO, GA4, CrUX y Screaming Frog **no** se implementan;
- **semántica de Search/GSC en el núcleo:** ninguna fuente, capability ni propiedad `search.*` en los catálogos de
  producción (decisión 7, alternativa C);
- modelos de dominio nuevos (`SearchPerformance` se conserva sin cambios para el futuro dominio GSC;
  `AIVisibilityObservation` no cambia);
- análisis, `Observation`, `DataAvailability`, Run (→ SPEC-PIPE-002);
- APIs, credenciales, rendering, almacenamiento columnar (ADR-032 diferida).

## 3. Estado actual [O] y resultado

| Pieza | Hoy | Tras esta especificación |
|---|---|---|
| Source | entidad `Source` (id slug, `source_type`, `metadata`) | + `SourceDescriptor` en `catalog/sources.yaml`; `SourceType` congelado |
| Capability | string `capability_id` sin catálogo | + `CapabilityDescriptor` en `catalog/capabilities.yaml` (normalizer y `absence_semantics` por modo) |
| Collector | `AcquisitionTask.acquire` + `RawSink` + `AcquisitionRunner` (ADR-035 K-1); `protocols.Collector` | contrato declarado por catálogo; tarea genérica de importación |
| Collection | sin `mode` ni `import_metadata`; huella = `source_id + capability_id + request` | `mode` obligatorio, inmutable y en la huella; `import_metadata` si y solo si `import_export` |
| Normalizer | por raw (`protocols.Normalizer`); crawl con frontera propia | **solo** por Collection (`protocols.CollectionNormalizer`), puro, con versiones de catálogo declaradas; driver genérico |
| Fallo de una unidad | aborta la Collection | la unidad se descarta y se cuenta |
| Resultado de normalización | inexistente | `NormalizationOutcome` (ADR-039 + ADR-041) |
| No autoridad en normalizados | `not_supported`, `not_available` + motivo | + `mapping_unverified` (ADR-039) |
| Slice de la Fase 0 | código de producción (`gsc_csv`, `search_ctr`, `ctr_opportunity`) | dominio de prueba en `tests/` con catálogos de prueba (§10) |

## 4. Contratos

### C1 — `SourceDescriptor` (`catalog/sources.yaml`)

- Campos (COLLECTOR_ARCHITECTURE §3): `id` (= `Source.id`, slug), `vendor`, `access_mode` (`api` | `export` |
  `crawl` | `manual` | `scrape`), `auth` (`oauth` | `service_account` | `api_key` | `none`), `cost_model`,
  `terms_notes`, `capabilities[]`.
- Estático; no es una entidad de storage (ADR-027). Los tipos del descriptor viven en `catalog` junto al cargador,
  con el mismo patrón que `finding_codes.yaml` [O].
- **Versión:** cada fichero de catálogo declara un campo `version` explícito. `code_version` no la sustituye.
- **Conjunto de catálogos inyectable:** el cargador recibe el conjunto de catálogos que debe usar y devuelve un
  `CatalogSet` (tipo de `catalog`, junto al cargador) con los catálogos cargados y sus versiones. Producción carga los
  catálogos de `catalog/`; los tests pueden cargar catálogos de prueba (§10) sin que estos entren en producción.
- **`SourceType`:** el enum queda **congelado**: no se amplía ni se usa para decidir nada nuevo. La autoridad sobre qué
  es una fuente es el catálogo. Su retirada es una limpieza posterior, fuera de esta especificación.
  `protocols.Collector.source_type` y `Source.source_type` siguen existiendo sin cambios.
- **Contenido de producción en esta especificación:** solo la fuente `native_crawler` y sus capabilities.

### C2 — `CapabilityDescriptor` (`catalog/capabilities.yaml`)

- Campos: `id` (p. ej. `crawl.page_inventory`), `measurement_kind` (uno de los 13 valores de COLLECTOR_ARCHITECTURE
  §7), `canonical_models[]`, `subject_kind` (`url` | `query` | `domain` | `entity` | `location` | `prompt`), `modes[]`.
- `measurement_kind` único por capability es el diseño **ya aceptado** en COLLECTOR_ARCHITECTURE §3; esta
  especificación no lo amplía ni lo cierra. Si pertenece a la capability o a cada salida/propiedad (caso PSI: campo y
  laboratorio en la misma respuesta, §7) sigue **abierto** y se decidirá al integrar PSI/CrUX. El crawler nativo solo
  necesita `crawl_observation`.
- **Coherencia del modo:** el `mode` de una Collection debe pertenecer a `modes[]` de su capability. Lo comprueba quien
  crea la Collection (collector, `AcquisitionRunner` o tarea genérica de importación) antes de guardar la revisión 1;
  el modelo no puede, porque exige consultar el catálogo (mismo principio que ADR-020). Un modo no admitido → la
  Collection no se crea.
- **Por cada modo admitido:**
  - `normalizer_id`: el normalizer que interpreta esa combinación (capability × modo). La **versión** es la del código
    del normalizer; el Run la fija al fijar el `NormalizationOutcome`. Nunca se elige un normalizer de forma implícita.
  - `absence_semantics`: si la falta de un sujeto en los datos puede interpretarse como ausencia y **qué condiciones
    exige** para ello en ese modo (C2.1).
- Para capabilities en `import_export`: referencia al **catálogo de importación** de la fuente **solo por id**, sin
  versión (el catálogo contiene sus **esquemas de export verificados**). **La capability declara qué contrato necesita;
  el normalizer declara qué versión exacta sabe interpretar** (`catalog_versions`, C6). Ninguna otra pieza declara esa
  versión. El contenido concreto de cada catálogo es de la especificación de la fuente.

**C2.1 — Finalización de la Collection ≠ completitud de la fuente.** El estado terminal de una Collection describe su
adquisición o ingesta (ADR-034, ADR-038 PD-6), **no** que la fuente haya cubierto todos los sujetos posibles.
`absence_semantics` declara, por modo, las condiciones necesarias para interpretar una ausencia de sujeto:

| Modo | Condiciones que puede declarar `absence_semantics` |
|---|---|
| `crawl` | estado de la Collection exigido (p. ej. `complete`, que ya excluye truncado y unidades fallidas, ADR-035 K-4) y el alcance cubierto por la petición |
| `import_export` | estado de la Collection exigido **y** las entradas de `import_metadata` que deben estar `known` (con el valor exigido, si aplica) para que la completitud de la herramienta de origen sea conocida; `Collection.status` nunca basta por sí solo |
| `pull_api` | estado de la Collection exigido y las condiciones de la respuesta que declare la fuente (p. ej. profundidad o límite de filas) |
| `manual_entry` | ninguna ausencia interpretable salvo que la especificación de la fuente declare lo contrario |

Si la capability no declara condiciones para un modo, en ese modo **ninguna** ausencia de sujeto es interpretable.
El análisis consume estas condiciones (SPEC-PIPE-002 A5, A7).

- La tabla anterior enumera **qué tipo** de condiciones puede declarar cada modo; la **estructura detallada** de
  `absence_semantics` (forma de las condiciones en el YAML) sigue **abierta** y se definirá con su primer consumidor (el
  vertical slice del crawler).
- **En esta especificación, el crawler nativo no declara condiciones** para ningún modo: por la regla anterior, ninguna
  ausencia de sujeto es interpretable sobre sus Collections hasta que el vertical slice las defina. Es el valor seguro.
- **Representación actual (no es una decisión sobre la estructura):** en `capabilities.yaml`, los modos de las
  capabilities del crawler nativo **no incluyen** la clave `absence_semantics`. Como su estructura sigue abierta,
  ninguna capability de producción la declara en esta especificación (criterio 1).
- **`absence_semantics` no declarada ≠ ausencia de sujeto interpretable.** Significa lo contrario: sin condiciones
  declaradas, **ninguna** ausencia de sujeto se puede inferir sobre esa capability y modo.

### C3 — `Collection.mode`

- `pull_api` | `import_export` | `crawl` | `manual_entry` (COLLECTOR_ARCHITECTURE §4.4).
- **Obligatorio** al crear la Collection e **inmutable**: entra en `IMMUTABLE_FIELDS` (ADR-034), junto con
  `import_metadata` (C4).
- **Forma parte de la huella:** `request_fingerprint` = sha256 del JSON canónico de
  `source_id + capability_id + mode + request` (enmienda de ADR-034 C-C propuesta en ADR-040). La separación entre
  modos es estructural y no depende de cómo cada fuente diseñe su `request`.
- Coste hoy: nulo en datos (no hay Collections guardadas en ningún store); los tests que construyen `Collection(` y el
  crawler nativo (`mode = crawl`) se actualizan.

### C4 — `Collection.import_metadata` (genérico)

Estructura de ADR-038 A1: `ImportMetadataEnvelope` (`catalog` con versión, `declared_by`, `notes`, `entries`),
entradas `known` | `unknown` | `not_applicable`, `basis` `declared` | `artifact_verified`.

- **Obligatorio si y solo si `mode = import_export`** (ADR-038 PD-5): una Collection `import_export` sin
  `import_metadata`, o una de otro modo con él, es inválida en el modelo.
- Inmutable entre revisiones (una corrección = Collection nueva con los mismos bytes): entra en `IMMUTABLE_FIELDS`.
- **Validación estructural** (modelo, al crear la Collection): forma del sobre y de cada entrada. Un sobre
  estructuralmente inválido **no crea** la Collection (ADR-039).
- **Conformidad con el catálogo de importación de la fuente** (campos obligatorios, valores conocidos obligatorios): se
  decide en la **normalización** y, si falla, es un fallo del marco → `rejected` (ADR-039, C6).

### C5 — Contrato de collector y campos diferidos

Se conserva ADR-035 K-1 (`AcquisitionTask`, `RawSink`, `AcquisitionRunner`, ciclo de vida, cobertura). La
generalización es **aditiva**:

- cada collector declara `source_id`, las `capability_id` que cubre y el `mode`; deben existir en los catálogos;
- **tarea genérica de importación de ficheros** (`import_export`): ingiere 1..N ficheros como RawArtifacts de una
  Collection con su `import_metadata`, sin interpretar su contenido. Los fallos de **ingesta** (fichero ilegible,
  vacío) son resultados de adquisición; la interpretación **no** es responsabilidad del collector (ADR-039,
  `pipeline-layers`).

**Campos diferidos de `Collection`:**

- **`source_version`: no se crea el campo genérico.** Regla de ubicación por modo:
  - `import_export` → entrada del `import_metadata` (la versión de la herramienta no es derivable del fichero);
  - `pull_api` → dentro de `request` (y por tanto de la huella);
  - `crawl` → `producer_version` del paso de provenance de cada raw (`AcquisitionRunner`).
- **`data_period`: no se crea el campo.** El periodo de los datos se deriva: en exports, de las fechas del propio
  fichero reflejadas en los objetos normalizados; en APIs, del rango del `request`; en el crawl, del momento de
  adquisición (principio de ADR-038 A1: "lo derivable no se declara"). Si una fuente futura no permitiera derivarlo,
  añadirlo sería un cambio aditivo. La especificación de GSC lo comprobará [VR].
- **Siguen diferidos** (ADR-034 C-D), sin cambios en esta especificación: `data_as_of`, `client_version`,
  `credential_alias`, `cost`, `duplicate_of`.

### C6 — Contrato de normalización por Collection

**Definición.** Normalizar una Collection es aplicar una función **determinista y total**:

```text
f(normalizer_id, normalizer_version, versiones de catálogo declaradas por el normalizer,
  conjunto sellado de raws de una Collection terminal, import_metadata si lo hay)
  → (objetos normalizados, exactamente un NormalizationOutcome)
```

La **unidad de interpretación** la declara cada normalizer: en el crawler nativo, un intercambio HTTP (sobre + cuerpo);
en un import, una fila o el fichero entero si es indivisible.

**Versiones de catálogo (C1 de la revisión):** cada normalizer declara las versiones exactas de los catálogos **cuya
modificación puede cambiar directamente su salida** (p. ej. el catálogo de importación de la fuente: esquemas de export
verificados, entradas exigidas), que la capability referencia solo por id (C2): la capability declara qué contrato
necesita y el normalizer declara qué versión exacta sabe interpretar. **No** incluye el catálogo global de capabilities
cuando este solo selecciona el normalizer o aporta información al análisis (`absence_semantics`), porque su cambio no
altera los objetos producidos; incluirlo obligaría a subir la versión de todos los normalizers por cualquier edición del
fichero. La **tabla de mapeo no es un catálogo**: va versionada con el normalizer (ADR-039, C8). Un normalizer sin
catálogos de los que dependa su salida (el crawler nativo) declara `catalog_versions` vacío. **La versión del normalizer
implica esas versiones:** cambiar un catálogo del que depende exige una versión nueva del normalizer. El driver
comprueba, antes de normalizar, que los catálogos cargados tienen las versiones declaradas; una discrepancia es un
**fallo del sistema** (excepción, sin registro). Así la identidad del registro (Collection, normalizer, versión) es
coherente con ADR-039 I-C sin incluir las versiones de catálogo en el id. Las versiones usadas se registran en el
`TransformationStep` del registro.

**Clases de fallo:**

| Clase | Definición | Ejemplos | Resultado |
|---|---|---|---|
| **Marco** | no se puede establecer qué son las unidades | esquema de export no reconocido, columnas exigidas ausentes, `import_metadata` no conforme con el catálogo | `rejected`, sin objetos (ADR-039) |
| **Unidad** | el marco es válido; una unidad está defectuosa | cuerpo sin sobre tras una interrupción, sobre sin campos, URL no http, fila que viola el modelo | la unidad se **descarta**, se cuenta por motivo y se sigue |
| **Sistema** | fallo nuestro, no de los datos | hash de un raw que no coincide al leerlo, error de E/S, raw de otra fuente en la Collection, versiones de catálogo que no coinciden, normalizer que no acepta la Collection o que no es el que el catálogo selecciona, bug | excepción; **ningún** `NormalizationOutcome` ni objeto persistido |

**No es un fallo:** un defecto de lo que **envió la fuente** (404, 5xx, cuerpo vacío, no decodificable, truncado) es un
**dato** y se representa en los objetos (ADR-035 K-3, ADR-036 I-5 y D-1j). Nunca se descarta.

`DiscardReason` (conjunto cerrado):

| Código | Significado |
|---|---|
| `unit_incomplete` | falta una parte de la unidad (cuerpo sin sobre, sobre sin cuerpo) |
| `unit_ambiguous` | las partes de la unidad no se pueden emparejar de forma única (varios candidatos para la misma parte); distinto de incompleta: no falta nada, sobra |
| `unit_malformed` | la unidad no se puede leer (JSON inválido, metadatos ausentes o desconocidos) |
| `unit_invalid` | la unidad se lee pero viola las restricciones del modelo normalizado |
| `unit_unsupported` | la unidad está en una versión o forma que este normalizer no interpreta |

**Contrato:**

```text
protocols.CollectionNormalizer (puro, sin escrituras):
  id: str                      # p. ej. "normalizers.http_exchange"
  version: str                 # semver; forma parte de la identidad determinista (ADR-037)
  catalog_versions: dict[str, str]   # solo catálogos que pueden cambiar su salida; puede ser vacío
  accepts: (source_id, capability_id, mode)
  normalize(collection, raws: protocols.RawReader) -> NormalizationResult

NormalizationResult (transitorio, no persistido):
  outcome: normalized | rejected
  objects: list[EntityModel]            # vacío si rejected
  discarded: list[DiscardedUnit]        # (raw_artifact_ids, locator, reason); vacío si rejected
  unverified_fields: dict[str, list[str]]   # modelo normalizado → campos canónicos en mapping_unverified
  reason_codes: list[str]               # obligatorio si rejected; vacío si normalized
  details: dict                         # solo nombres, huellas y códigos (DATA_GOVERNANCE.md)

NormalizationDriver (genérico, en `normalizers`; el único que escribe):
  run(store: protocols.NormalizationStore, catalogs: catalog.CatalogSet, collection_id, normalizer)
      -> NormalizationOutcome
    # catalogs = catálogos cargados (C1), recibidos explícitamente
    1. lee la Collection con store.get_collection: status, source_id, capability_id, mode, import_metadata, request
    2. precondición: la Collection está en un estado terminal distinto de `not_attempted`
    3. selección: normalizer.accepts coincide con (source_id, capability_id, mode) de la Collection, y el
       normalizer_id que `catalogs` declara para (capability × mode) es normalizer.id
    4. versiones: cada catálogo de normalizer.catalog_versions está en `catalogs` con exactamente esa versión
    5. result = normalizer.normalize(collection, store)
    6. persiste cada objeto con put_idempotent
    7. persiste los índices de objetos y de unidades descartadas con put_normalization_index (C9)
    8. persiste el NormalizationOutcome con put_idempotent  ← siempre el último
```

- **Pasos 1–4:** si fallan, es un **fallo del sistema**: excepción, sin `NormalizationOutcome` y sin ningún objeto
  persistido (nada se escribe antes del paso 6). La comprobación de selección es del driver, no del modelo
  `Collection` (que no puede consultar catálogos); complementa la de C2, que impide crear una Collection con un modo no
  admitido.

- **Precondición:** se normaliza **cualquier estado terminal salvo `not_attempted`** (`complete`, `partial`,
  `failed`), también con cero raws; **nunca** `requested` ni `acquiring`. Una Collection `import_export` `failed` sin
  ficheros produce `normalized` con cero objetos, **no** `rejected`: no hay marco que rechazar, y el fallo ya está en
  la adquisición. En un estado terminal el conjunto de raws está sellado (ADR-034). Pedir la normalización de una
  Collection que no cumple la precondición (`requested`, `acquiring` o `not_attempted`) es un **fallo del sistema**
  (paso 2): excepción **antes de cualquier persistencia**, sin `NormalizationOutcome` ni objetos. `not_attempted`
  nunca tiene registro (no hubo adquisición). Juzgar la calidad de una Collection
  `partial` o `failed` es del análisis (SPEC-PIPE-002 A7), no del normalizer.
- **Sin umbral en el normalizer:** "demasiados descartes" es un juicio del análisis y del informe. Si se descartan
  **todas** las unidades, el resultado sigue siendo `normalized` con cero objetos y n descartes: es un diagnóstico
  distinto de `rejected` ("crawl corrupto" frente a "fichero equivocado").
- **Protocolo por raw:** `protocols.Normalizer` se **retira**. El único contrato público de normalización es
  `CollectionNormalizer`; un normalizer puede tener ayudas privadas por raw o por unidad.
- **Capas (import-linter):** el contrato vive en `protocols`; el driver en `normalizers`, dependiendo solo de los
  `Protocol`s de C9 (sin importar `storage`), como hoy `normalize_collection`. No se añade capa.
- **`RawReader` pasa a `protocols`:** hoy [O] es un `Protocol` definido en `normalizers/http_exchange.py`
  (`raw_artifacts_of`, `read_raw_bytes`); `protocols.CollectionNormalizer` no puede referirse a él allí sin que
  `protocols` importe `normalizers`. Se mueve a `protocols` en L3, sin cambiar sus métodos.

### C7 — `NormalizationOutcome` (ADR-039 + ADR-041)

| Campo | Regla |
|---|---|
| `id` | determinista: función de (`collection_id`, `normalizer_id`, `normalizer_version`); la versión del normalizer implica sus versiones de catálogo (C6) |
| `collection_id`, `normalizer_id`, `normalizer_version` | obligatorios |
| `outcome` | `normalized` \| `rejected` (sin tercer estado) |
| `object_counts` | por tipo de modelo; cero es válido; vacío si `rejected` |
| `discarded_units` | `dict[DiscardReason, int]`; vacío o ceros si no hay descartes; vacío si `rejected` |
| `unverified_fields` | modelo normalizado → nombres de campos canónicos en `mapping_unverified` en esta normalización; nunca valores; vacío si `rejected` |
| `objects_digest` | sha256 de los ids ordenados de todos los objetos emitidos; permite verificar lo que se lee sin listar ids |
| `inputs_digest` | sha256 de los `raw_hash` ordenados de **todos** los raws cubiertos, incluidos los de unidades descartadas |
| `reason_codes` | conjunto cerrado por catálogo y versión; obligatorio si `rejected`; vacío si `normalized` |
| `details` | solo nombres de cabecera, huellas y códigos; nunca valores de datos |
| `provenance` | de adquisición: `run_id = None`, `collection_ids`, `raw_artifact_ids` cubiertos, un `TransformationStep` determinista (I-12) con las versiones de catálogo usadas y, en imports, la huella del sobre de `import_metadata` y la huella de cabeceras |

- Solo revisión 1. **No** lista los ids de los objetos: el crawl puede producir miles; la lista la mantiene el índice
  interno del storage (C9) y se comprueba con `objects_digest`.
- La lista de unidades descartadas tampoco está en el modelo: la guarda el índice interno (C9). El modelo lleva los
  recuentos, que son autoritativos.

### C8 — Mapeo, no autoridad y `mapping_unverified` (ADR-039)

**`unavailable` significa no autoritativo, no necesariamente ausente.** Un campo que aparece en el mapa `unavailable`
de un objeto normalizado **no se puede leer como hecho autoritativo**, por uno de tres motivos (ADR-039, enmienda de
D-1e):

| Nivel de `Unavailability` | ¿Ausencia del dato? | Qué afirma |
|---|---|---|
| `not_supported` | sí | la fuente nunca da este campo |
| `not_available` + motivo | sí | la fuente podría darlo, pero esta adquisición no permite conocerlo |
| `mapping_unverified` | **no** | el dato existe en el RAW, pero la correspondencia con el campo canónico no está verificada |

Todo consumidor distingue el nivel: solo `not_supported` y `not_available` son ausencia del dato. Se **conservan** los
nombres `Unavailability`, `unavailable` y `FieldUnavailability.availability`. La docstring actual de `Unavailability`
(`models/enums.py`, "Exactly the two ADR-028 `DataAvailability` values") está desactualizada desde ADR-039; al
implementar L0 debe decir: "why a normalized field is not authoritative (ADR-036 D-1e as amended by ADR-039); not
`DataAvailability`". Esta especificación no cambia código.

**Tabla de mapeo en dos niveles** (por normalizer y esquema de entrada, **versionada con el normalizer**, no un catálogo
independiente, ADR-039; solo para normalizers que mapean columnas externas; unifica la formulación por columna de
ADR-039 con la formulación por campo):

1. **columna de origen → campo canónico:** `mapped` | `unverified`. Una columna sin entrada en esta tabla es **solo
   RAW**: existe en el RAW y no se interpreta (p. ej. ADR-036 A2.3).
2. **campo canónico:** exactamente uno de `mapped` (alimentado por columnas `mapped`), `unverified` (alimentado por
   alguna columna `unverified`) o `not_supported` (ninguna columna lo alimenta).

**Qué es `mapping_unverified`:** un **estado del mapeo** (capa de mapeo, normalizer) cuya consecuencia en NORMALIZED es
la no autoridad del campo. **No** es un valor de `DataAvailability`, ni un motivo de `not_available`, ni un aviso.

- Un campo `unverified` va en `unavailable` como `mapping_unverified`, con valor vacío y sin motivo; el RAW conserva el
  dato. `FieldUnavailability` solo valida su propio nivel y motivo (sin motivo para `mapping_unverified`): **no conoce
  el valor del campo**. La regla "valor vacío (`None` o `[]`)" la aplica el **modelo propietario**, con la misma
  comprobación que hoy [O] hace `_check_unavailable` (`models/crawl.py`) para `not_supported` y `not_available`,
  ampliada a `mapping_unverified`.
- **El sistema puede afirmar:** que ese campo no es autoritativo en esa normalización, por qué columna y con qué versión
  de normalizer, y que el RAW contiene la columna.
- **No puede afirmar:** el valor, que exista o no un valor, vacío, cero, función desactivada ni ninguna conclusión de
  presencia o ausencia.
- Como la tabla es por esquema y versión, el estado es **uniforme** para todos los objetos de una normalización: se
  registra una vez en `NormalizationOutcome.unverified_fields` (C7).
- Solo un cambio de especificación o de ADR pasa un campo a `mapped`, con versión nueva del normalizer.
- El crawler nativo no tiene campos `unverified` (su extracción está definida en código y probada, ADR-036).
- En el análisis, un campo `unverified` no produce observación (SPEC-PIPE-002 A5).

### C9 — Contrato de lectura y storage

**Contrato de lectura** (`protocols`; lo usan el driver y el resolvedor de SPEC-PIPE-002, ninguno de los dos importa
`storage` ni `FilesystemRepository`):

```text
NormalizationReader (Protocol):
  get_outcome(outcome_id) -> NormalizationOutcome
  outcomes_of(collection_id) -> list[NormalizationOutcome]
  objects_of(outcome_id) -> list[EntityModel]        # por el índice interno
  discarded_units_of(outcome_id) -> list[DiscardedUnit]
```

**Contrato de escritura del driver** (`protocols`; el driver no importa `storage`):

```text
NormalizationStore (Protocol) = RawReader + NormalizationReader +:
  get_collection(collection_id) -> Collection                  # estado, source_id, capability_id, mode,
                                                               # import_metadata, request (solo lectura)
  put_idempotent(obj) -> str                                   # como protocols.Repository (ADR-037)
  put_normalization_index(outcome_id, object_ids, discarded) -> None
      # escribe los índices internos de objetos y de unidades descartadas de un registro;
      # idempotente: mismos datos → no-op; datos distintos → error de integridad
```

Es el contrato **mínimo** de adquisición/normalización que necesita el driver; **no** es un `Repository` genérico (no
expone `put` ni lecturas de otras entidades). `NormalizationReader` forma parte de él por decisión de RQ-1 (el store
de normalización ofrece la lectura de sus propios resultados con el mismo contrato). Ninguno de los pasos 1–8 del
driver (C6) lo exige; su inclusión no añade pasos al driver ni cambia su comportamiento.

`RawReader` (movido a `protocols`, C6) y `protocols.Repository` (`get`, `get_many`, `put`, `put_idempotent`) no
cambian. El actual `CrawlNormalizationStore` de `normalizers/http_exchange.py` [O] queda sustituido por
`NormalizationStore`.

**Implementación (`FilesystemRepository`):**

- índice interno por registro con los ids de sus objetos, verificado contra `objects_digest` al leer (discrepancia →
  error de integridad);
- índice interno por registro con las unidades descartadas (`raw_artifact_ids`, localizador, motivo; sin valores);
- los índices se escriben con `put_normalization_index` antes del registro (C6, paso 7) y son idempotentes;
- son un detalle de implementación: no cambian modelos. Revisar con ADR-032 si cambia el almacenamiento.

### C10 — Comportamiento del crawler nativo

| Situación | Hoy [O] | Tras esta especificación |
|---|---|---|
| Cuerpo sin sobre, o sobre sin cuerpo | `ExchangeIntegrityError`, aborta | descarte `unit_incomplete` |
| Varios cuerpos candidatos para un sobre | aborta | descarte `unit_ambiguous` de los sobres afectados (el desempate determinista de cuerpos idénticos sigue **abierto**, §8) |
| `http_role` desconocido o metadatos ausentes | aborta | descarte `unit_malformed` |
| Sobre con JSON inválido o sin campos obligatorios | excepción no capturada (`KeyError`/`JSONDecodeError`) | descarte `unit_malformed` |
| Versión de sobre desconocida | aborta | descarte `unit_unsupported` |
| URL pedida no http(s), o el sobre no describe su cuerpo | aborta | descarte `unit_invalid` |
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
- **P-5** Normalización determinista: mismos raws + `import_metadata` + normalizer y versión (que implica las versiones
  de catálogo) → mismos objetos, mismos descartes, mismos `unverified_fields` y mismo registro (ADR-036 I-12, ADR-039
  I-C).
- **P-6** Un rechazo no produce objetos de evidencia ni descartes (ADR-039 I-B).
- **P-7** Una entrada en `unavailable` significa no autoritativo, no necesariamente ausente; solo `not_supported` y
  `not_available` son ausencia del dato. Un campo fuera de `unavailable` es autoritativo (ADR-039).
- **P-8** Catálogos estáticos y versionados; añadir una fuente = añadir entradas de catálogo, no valores de enum
  (ADR-027). `SourceType` no se amplía.
- **P-9** Ningún dato de cliente en catálogos, registros, índices de descartes, fixtures ni tests (DATA_GOVERNANCE.md).
- **P-10** Ninguna pieza de esta especificación contiene semántica de dominio de una fuente concreta; los catálogos de
  producción no contienen entradas de Search/GSC.
- **P-11** `rejected` solo por fallos del marco; un fallo de unidad nunca rechaza la Collection.
- **P-12** Un defecto de lo que envió la fuente es un dato, nunca un descarte.
- **P-13** Un fallo del sistema (incluida una discrepancia de versiones de catálogo) no escribe `NormalizationOutcome`
  ni se convierte en descarte.
- **P-14** Solo se normalizan Collections terminales distintas de `not_attempted`.
- **P-15** `mode` es inmutable, forma parte de la huella y pertenece a `modes[]` de su capability; `import_metadata`
  existe si y solo si `mode = import_export` y es inmutable.
- **P-16** Si `discarded_units` > 0, sobre esa Collection no se puede concluir la ausencia de un sujeto (SPEC-PIPE-002
  O-4).
- **P-17** La finalización de una Collection no implica completitud de la fuente; las condiciones de ausencia las
  declara `absence_semantics` por modo.
- **P-18** La versión de un normalizer implica las versiones de los catálogos que pueden cambiar su salida; la única
  declaración de esas versiones es `catalog_versions` del normalizer (la capability referencia el catálogo solo por
  id); la tabla de mapeo va versionada con el normalizer.
- **P-19** El driver solo normaliza una Collection con el normalizer que la acepta y que el catálogo selecciona para su
  capability × modo; si no, fallo del sistema sin registro ni objetos.

## 6. Dependencias

- **Requiere:** ADR-039 (aceptada), ADR-038 A1 (estructura aceptada), ADR-027 (diseño aceptado); ADR-040 y ADR-041
  (aceptadas el 2026-10-04).
- **Lo necesita:** SPEC-PIPE-002 (el Run fija `NormalizationOutcome`), el vertical slice del crawler nativo, y toda
  fuente futura (GSC, GEO, GA4, CrUX, Screaming Frog).

## 7. ADRs

| ADR | Estado | Contenido | Enmienda o implementa (aplicado el 2026-10-04 como notas en esas ADR) |
|---|---|---|---|
| **ADR-040** — Catálogos de fuentes y capabilities, `Collection.mode` y contrato de collector | ACEPTADA (2026-10-04) | C1, C2 (incl. C2.1), C3, C4 (obligatoriedad), C5 | implementa ADR-027; enmienda ADR-034 C-C (huella) e `IMMUTABLE_FIELDS`; concreta la consecuencia de ADR-027 sobre `SourceType`; generaliza ADR-035 K-1 de forma aditiva |
| **ADR-041** — Contrato de normalización por Collection | ACEPTADA (2026-10-04) | C4 (reparto), C6, C7, C8, C9, C10, dominio de prueba (§10) | implementa ADR-039 y ADR-038 A1; amplía ADR-039; sustituye ADR-036 D-1d; enmienda ADR-036 I-13 |

## 8. Decisiones

| Id | Decisión | ADR |
|---|---|---|
| OD-P1 | `SourceType` congelado; el catálogo es la autoridad; retirada posterior | 040 |
| OD-P2a | `mode` obligatorio e inmutable (`IMMUTABLE_FIELDS`) | 040 |
| OD-P2b | `mode` dentro de `request_fingerprint` | 040 |
| OD-P3 | se normaliza todo estado terminal salvo `not_attempted`, también con cero raws | 041 |
| OD-P4 | recuentos + `objects_digest` + `inputs_digest` + descartes + `unverified_fields`; sin lista de ids en el modelo | 041 |
| OD-P5 | se retira `protocols.Normalizer`; solo `CollectionNormalizer` | 041 |
| OD-P6a | sin `source_version` genérico; regla de ubicación por modo | 040 |
| OD-P6b | sin `data_period`; el periodo se deriva (principio; GSC lo comprobará) | 040 |
| OD-P7 | contrato de lectura + índices internos verificados con digests | 041 |
| N1 | `normalized` \| `rejected`; descartes por unidad con `DiscardReason`; tres clases de fallo | 041 |
| N4 | el catálogo declara el normalizer por capability × modo | 040 |
| N5 | `version` explícita en cada catálogo | 040 |
| Decisión 7 | alternativa C: el slice de la Fase 0 pasa a ser un dominio de prueba; nada de `search.*` en producción | 040, 041 |
| C1 | la versión del normalizer implica sus versiones de catálogo; discrepancia = fallo del sistema | 041 |
| RC-3 | `catalog_versions` solo incluye catálogos cuya modificación cambia la salida; no el de capabilities si solo selecciona o informa al análisis | 041 |
| RC-4 | la tabla de mapeo va versionada con el normalizer; no hay catálogo de mapeo | 041 |
| RC-11 | `Collection.mode` ∈ `modes[]` de la capability, comprobado al crear la Collection | 040 |
| RQ-1 | `NormalizationStore` mínimo con lectura de Collection; el driver recibe los catálogos cargados | 041 |
| RQ-2 | el driver comprueba `accepts` y el `normalizer_id` del catálogo antes de normalizar | 041 |
| RQ-3 | la capability referencia el catálogo de importación solo por id; la versión la declara el normalizer | 040, 041 |
| C2 | `absence_semantics` por modo; finalización de Collection ≠ completitud de la fuente | 040 |
| C6 / OD-A3 (normalización) | tabla en dos niveles; `unverified_fields`; `unavailable` = no autoritativo | 041 |
| C10 | contrato de lectura `NormalizationReader` en `protocols` | 041 |
| C11 | `unit_ambiguous` para varios candidatos | 041 |
| C12 | `import_metadata` si y solo si `mode = import_export` | 040 |

**Siguen abiertas (no bloquean):**

- desempate determinista de cuerpos idénticos en I-13 [VR: comprobar si el crawler puede producir el caso];
- retirada definitiva de `SourceType`;
- estructura detallada y contenido de `absence_semantics` (se fijan con su primer consumidor: el vertical slice; hasta
  entonces el crawler nativo no declara condiciones);
- `measurement_kind` por capability o por salida/propiedad (se decide al integrar PSI/CrUX);
- representación de la ausencia de campos, tipo de valor y cardinalidad (catálogo de propiedades del vertical slice;
  SPEC-PIPE-002);
- Screaming Frog (aparcada; B-4, B-5, B-6 y PD-4 sin cambios).

## 9. Plan de implementación por capas

**Autorización (AUTHORIZE del usuario, 2026-10-04):** implementación **autorizada** para las capas L0–L5 de esta
especificación, con el alcance exacto de los contratos C1–C10, los invariantes P-1…P-19 y los criterios de aceptación de
§11, bajo ADR-040 y ADR-041 (aceptadas). **Gates obligatorios por capa**, en orden: L0 → L1 → L2 → L3 → L4 → L5, y en
cada una IMPLEMENT → TEST → VALIDATE; una capa no empieza hasta que la anterior esté VALIDATED; FREEZE al final. Para
cada capa se informa: qué se implementó, ficheros cambiados, tests ejecutados y resultado, regresiones, validación contra
la especificación y si queda VALIDATED. **Si una capa falla: STOP** (no se continúa a la siguiente) y el problema se
clasifica como *implementation defect*, *specification contradiction*, *missing contract*, *unresolved decision* o *test
defect*; ante una contradicción real con esta especificación o con una ADR aceptada, se para y se pide decisión antes de
tocar la arquitectura. **Fuera del alcance:** SPEC-PIPE-002, ADR-042 y ADR-043; los puntos OPEN FOR PIPE-002; y todas
las decisiones abiertas de §8 (`measurement_kind` por capability o salida, `absence_semantics`, `access_mode` ↔ `mode`,
ubicación de `DiscardedUnit`, `SearchPerformance`/GSC, desempate de cuerpos idénticos, `SourceType`, consumo de la
normalización por un Run, Screaming Frog), sin abstracciones especulativas para resolverlas. Sin LLM, agentes ni
workflows; sin alterar el histórico de la Fase 0. Estado de capas: L0 IMPLEMENTED y VALIDATED (2026-10-22); L1–L5 pendientes.

Cada capa termina con pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones ni reducir el alcance de los
tests.

| Capa | Contenido | Depende de |
|---|---|---|
| L0 | modelos y enums: `Collection.mode` e `import_metadata` (si y solo si `import_export`), ambos en `IMMUTABLE_FIELDS`, `mode` en la huella; `NormalizationOutcome`; `DiscardReason`; `MeasurementKind` con **exactamente** los 13 valores de COLLECTOR_ARCHITECTURE §7 (necesario para validar el catálogo en L1; no decide si pertenece a capability o a salida); nivel `mapping_unverified` y su comprobación de valor vacío en los modelos propietarios (C8); docstring de `Unavailability` (C8); schemas; actualización de los tests que construyen `Collection` | ADR-040, ADR-041 aceptados |
| L1 | catálogos YAML versionados + tipos + cargador con conjunto de catálogos inyectable; entradas de producción solo del crawler nativo (normalizer por modo; **sin** condiciones de `absence_semantics`, C2.1) | L0 |
| L2 | contrato de collector declarado por catálogo (aditivo); comprobación `mode` ∈ `modes[]` al crear la Collection (C2); tarea genérica de importación; transporte de fixtures | L1 |
| L3 | `protocols`: `CollectionNormalizer` (se retira `Normalizer`), `RawReader` (movido desde `normalizers`), `NormalizationReader` y `NormalizationStore` (con `get_collection`); `NormalizationDriver` (lectura de la Collection, comprobaciones de selección y de versiones de catálogo); migración de `HttpExchangeNormalizer` (descartes, C10) | L0, L2 |
| L4 | índices internos de storage e implementación de `NormalizationReader` y `NormalizationStore` (C9) | L3 |
| L5 | tests de contrato genéricos (lista abajo) y **dominio de prueba** (§10) por el driver | L1–L4 |

**Tests de contrato de COLLECTOR_ARCHITECTURE §12 en L5:**

| Test | En L5 | Cómo |
|---|---|---|
| T-01 raw preservation | sí | normalizar no altera el raw |
| T-02 provenance | sí | objetos y registro llegan a Collection → RawArtifact → `source_id` + `request_fingerprint` |
| T-03 schema version | reinterpretado | esquema de export no reconocido → `rejected` (dominio de prueba); versión de sobre desconocida → descarte `unit_unsupported` (crawler nativo) |
| T-04 deterministic normalization | sí | mismos raws + normalizer y versión → mismos objetos, descartes y registro |
| T-05 idempotency | sí | repetir la normalización es un no-op (objetos, índices, registro) |
| T-07 partial collection | reinterpretado | una Collection `partial` se normaliza con lo obtenido; la disponibilidad por sujeto es de SPEC-PIPE-002 |
| T-09 invalid source response | reinterpretado | unidad ilegible → descarte `unit_malformed`; marco de import inválido → `rejected`; el raw se conserva |
| T-06 duplicate collection | **no** | `duplicate_of` sigue diferido (ADR-034 C-D) |
| T-08 missing data | **no** | `DataAvailability` es de SPEC-PIPE-002 y el caso es de GSC |
| T-10 timeout | **no** | el comportamiento de transporte y timeout ya está cubierto por los tests de la 1B.2 (`tests/test_native_crawler.py`) y esta especificación no modifica ese contrato |
| T-11 authentication, T-12 rate limit | **no** | esta especificación no modifica el transporte ni incluye ninguna fuente con autenticación o límites de API |

Nada de SPEC-PIPE-002 se implementa antes de que esta especificación esté VALIDATED.

**Estado intermedio del slice de la Fase 0 (desde L5 hasta SPEC-PIPE-002 M3):** `GscCsvNormalizer` y el CSV sintético
pasan al dominio de prueba en L5, pero `SearchCtrAnalyzer`, `CtrOpportunityRule` y el código de finding
`SEARCH.CTR_BELOW_EXPECTED` siguen en `src` con sus contratos actuales hasta M3. En ese intervalo, la prueba de extremo
a extremo (`tests/test_vertical_slice.py` y `tests/test_provenance.py`) combina la normalización del dominio de prueba
(por el driver, con su `NormalizationOutcome`) con el analyzer, la regla y el informe actuales, y **debe seguir en
verde**: se adapta, no se elimina ni se reduce.

**Tests que cambian de comportamiento (no se eliminan):** los cuatro casos de `tests/test_crawl_normalization.py` que
hoy esperan `ExchangeIntegrityError` (`expected exactly one body` → `unit_ambiguous`/`unit_incomplete` según el caso,
`bodies without an envelope` → `unit_incomplete`, `unknown http_role` → `unit_malformed`, `does not describe body` →
`unit_invalid`) pasan a comprobar el descarte con su motivo y el resto de la Collection normalizada. La cobertura se
mantiene o aumenta.

## 10. Dominio de prueba (sustituye al vertical slice de la Fase 0) y GSC como referencia conceptual

**Dominio de prueba (decisión 7, alternativa C).** El slice de la Fase 0 deja de ser código de producción:

- `GscCsvNormalizer` (migrado a `CollectionNormalizer`), el CSV sintético y, en SPEC-PIPE-002, `SearchCtrAnalyzer` y
  `CtrOpportunityRule` pasan a `tests/` como un **dominio de prueba**;
- el dominio de prueba usa **catálogos de prueba** (fuente, capability, catálogo de importación y, en SPEC-PIPE-002,
  propiedades), cargados solo por los tests (C1). Ids: la **fuente** es el slug `fixture` (`Source.id` debe cumplir
  `^[a-z][a-z0-9_]*$` [O], `models/source.py`; `SourceType.FIXTURE` ya existe [O]); las **capabilities, catálogos y
  propiedades** usan el prefijo `fixture.` (p. ej. `fixture.performance`). Recorre la importación genérica
  (`mode = import_export`, con `import_metadata`), el driver, los descartes (fila inválida → `unit_invalid`) y el
  rechazo (columnas exigidas ausentes → `rejected`);
- el modelo `SearchPerformance` se **conserva** en `models` sin cambios, disponible para el futuro dominio GSC;
- el código de finding `SEARCH.CTR_BELOW_EXPECTED` sale del catálogo de findings de producción cuando la regla sale de
  `src` (SPEC-PIPE-002 A7, capa M3); esta especificación no lo toca;
- el código de la Fase 0 no se pierde: queda como referencia de reutilización para la especificación de GSC
  (REUSE_INVENTORY).

**GSC como referencia conceptual (no se implementa):**

| Paso | Contrato | Resultado |
|---|---|---|
| Fuente | C1 | `gsc`: `access_mode` `export` (y `api` en el futuro) |
| Capability | C2 | `search.performance`: `measurement_kind` `search_reported`, modelo `SearchPerformance`, `subject_kind` query/url; por modo, normalizer y `absence_semantics` ("sin fila ≠ 0"; en `import_export`, condiciones sobre el contexto del export) |
| Collection | C3, C4 | `mode = import_export` (en la huella), con `import_metadata` y catálogo de importación de GSC |
| Ingesta | C5 | la tarea genérica ingiere 1..N ficheros del export como raws de una Collection |
| Normalización | C6–C8 | esquema no identificado → `rejected`; fila inválida → descarte `unit_invalid`; resto → `SearchPerformance` |

Hallazgos [I], sin afirmar detalles del export no verificados:

1. **La normalización por Collection es necesaria:** un export puede constar de varios ficheros relacionados [VR].
2. **El reparto declarado/derivado de ADR-038 A1 es suficiente** [VR: contenido exacto del export].
3. **`absence_semantics` por modo es imprescindible:** "sin fila" en GSC no es cero (T-08) y la completitud del export
   no se deduce del estado de la Collection (C2.1).
4. **El periodo de los datos se deriva** del fichero y viaja en los objetos [VR: que el export lo contenga].
5. **Truncado del export desconocido:** mismo patrón que ADR-038 (en `import_metadata`, nunca inferido).

## 11. Criterios de verificación

**Para pasar de UNDER_REVIEW a VERIFIED** — *las cinco condiciones están cumplidas; SPEC-PIPE-001 pasó a VERIFIED
por DECIDE del usuario el 2026-10-04. VERIFIED no autoriza la implementación.*

Observaciones del VERIFY final de §11 que se mantienen como observaciones (no impiden VERIFIED):

- §11.4 enumera como informativas las menciones a SPEC-PIPE-002 en C2.1, C8 y C9; también hay menciones informativas
  en C6 (precondición), P-16 y §9–§10 (estado intermedio hasta M3);
- en §11.1, el criterio 10 (`objects_digest`) se relaciona solo de forma indirecta con T-02;
- el estado intermedio de §9 termina en SPEC-PIPE-002 M3 (plan de migración, no requisito de VERIFIED);
- la ubicación de `DiscardedUnit` sigue abierta (sus campos están definidos);
- los nombres de los tests nuevos de §11.1 son orientativos.

Condiciones:

1. VERIFY superado sobre esta especificación, ADR-040 y ADR-041 (primer y segundo VERIFY: FAIL sin bloqueos,
   2026-09-30, cambios aplicados; VERIFY final limitado: PASS WITH OBSERVATIONS, 2026-09-30, observaciones aplicadas
   el 2026-10-04) — **cumplido**;
2. ADR-040 y ADR-041 aceptados — **cumplido** (DECIDE, 2026-10-04);
3. **sin contradicciones dentro de su propio alcance** (contratos C1–C10, invariantes P-1…P-19, plan L0–L5 y
   criterios de aceptación) **ni con las ADR aceptadas que lo gobiernan** (ADR-025…ADR-041, con las enmiendas de
   ADR-040 y ADR-041 aplicadas) — *reformulada el 2026-10-04 — **cumplida** (VERIFY final de §11: PASS, 2026-10-04)*.
   - Las diferencias con SPEC-PIPE-002 **no** impiden que esta especificación alcance VERIFIED. **Dirección de la
     dependencia:** SPEC-PIPE-002 debe alinearse después con las interfaces y decisiones aceptadas de esta
     especificación, no al revés.
   - Quedan registrados, **sin resolver**, como **OPEN FOR PIPE-002**:
     1. SPEC-PIPE-002 M0 duplica `MeasurementKind`, que esta especificación crea en L0;
     2. SPEC-PIPE-002 A4.1 presupone que `measurement_kind` pertenece a la capability (decisión abierta, §8);
     3. el `RuleContext` de SPEC-PIPE-002 presupone una estructura de `absence_semantics` que sigue abierta (C2.1).
4. **interfaz para consumidores futuros definida y coherente**, sin depender de SPEC-PIPE-002 — *reformulada el 2026-10-04 — **cumplida** (VERIFY final de §11: PASS, 2026-10-04)*:
   - `NormalizationOutcome` está definido (C7);
   - `NormalizationReader` está definido (C9);
   - `CollectionNormalizer` está definido (C6);
   - sus contratos son coherentes entre sí y con `NormalizationStore` y el driver (C6, C9);
   - un consumidor futuro puede usarlos sin que esta especificación dependa de ninguna implementación concreta de
     SPEC-PIPE-002. Las menciones a SPEC-PIPE-002 en esta especificación (C2.1, C8, C9) son **informativas**: describen
     cómo la usará un consumidor, no imponen requisitos a esta especificación.

   La compatibilidad concreta con SPEC-PIPE-002 se comprueba **después**, dentro del VERIFY de SPEC-PIPE-002:

   ```text
   SPEC-PIPE-001 VERIFIED  →  SPEC-PIPE-002 se adapta y se verifica contra SPEC-PIPE-001
   (nunca: SPEC-PIPE-002 VERIFIED → SPEC-PIPE-001 VERIFIED)
   ```
5. **plan de tests por criterio de aceptación escrito, sin código** — *escrito el 2026-10-04 (§11.1) — **cumplida** (VERIFY final de §11: PASS, 2026-10-04)*.

**Criterios de aceptación de la implementación futura:**

1. catálogos válidos, versionados y cargados; un `source_id`, `capability_id` o normalizer fuera de catálogo se
   rechaza; los catálogos de producción no contienen la fuente `fixture` ni entradas `search.*` o `fixture.*`; un
   `measurement_kind` fuera de los 13 valores de §7 se rechaza; las capabilities de producción del crawler nativo no
   declaran `absence_semantics` en ninguno de sus modos (P-17); una capability que declare versión para su catálogo de
   importación es un catálogo inválido (P-18);
2. `mode` obligatorio; cambiarlo en una revisión → `LifecycleError`; misma petición con distinto `mode` → huella
   distinta; `import_metadata` presente si y solo si `mode = import_export`, y cambiarlo en una revisión →
   `LifecycleError`; una Collection con un `mode` que no está en `modes[]` de su capability no se crea;
3. un import genérico ingiere ficheros sin interpretarlos; los fallos de ingesta son resultados de adquisición;
4. regresión del crawler nativo: su salida es **semánticamente equivalente** a la actual (mismo contenido de
   `CrawlResource` y `HtmlDocument`: URL, respuesta, estado del documento, campos extraídos, enlaces y `unavailable`),
   comparada sin ids, sin `step_id` ni metadatos de ejecución; si `NORMALIZER_VERSION` cambia en L3, los ids
   deterministas cambian con ella y la **identidad técnica** no forma parte de la regresión; si no cambia, los ids
   también coinciden. Además, produce un registro `normalized` con recuentos, digests, cero descartes y
   `unverified_fields` vacío;
5. un crawl sintético con un cuerpo huérfano produce `normalized` con `unit_incomplete = 1` y el resto de los objetos;
   uno con dos cuerpos candidatos produce `unit_ambiguous`;
6. repetir una normalización es un no-op (objetos, índices y registro); salida distinta con la misma versión →
   `IdempotencyConflictError`;
7. un fallo del sistema a mitad de normalización no deja registro, y los objetos sin registro no se consideran
   completos; unas versiones de catálogo cargadas distintas de las declaradas → excepción sin registro; editar el
   catálogo de capabilities sin cambiar catálogos de salida no invalida ningún normalizer;
8. un rechazo sintético (cabeceras de `example.com`) produce cero objetos, cero descartes, un registro `rejected` y la
   Collection sin cambios;
9. una Collection `acquiring` o `not_attempted` no se normaliza; una `failed` o `complete` con cero raws (incluido un
   import `failed` sin ficheros) produce `normalized` con cero objetos;
10. `objects_digest` coincide con los objetos recuperados por `NormalizationReader.objects_of`;
11. un objeto normalizado con un campo declarado `mapping_unverified` y un valor no vacío → error de validación del
    modelo propietario; `FieldUnavailability(mapping_unverified)` con motivo → error; un normalizer de prueba con un
    campo `unverified` lo registra en `unverified_fields`;
12. el dominio de prueba recorre importación, driver, descarte y rechazo; la prueba de extremo a extremo de la Fase 0
    sigue en verde durante el estado intermedio (§9);
13. repetir `put_normalization_index` con los mismos datos es un no-op; con datos distintos, error de integridad;
14. el driver lee la Collection solo a través de `NormalizationStore.get_collection` y recibe los catálogos cargados
    como parámetro (comprobable con un store y unos catálogos de prueba);
15. un normalizer cuyo `accepts` no coincide con (`source_id`, `capability_id`, `mode`) de la Collection, o distinto
    del `normalizer_id` que el catálogo declara para capability × modo → excepción, sin registro y sin objetos
    persistidos; lo mismo si la versión del catálogo de importación cargado difiere de la que declara el normalizer;
16. pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones.

### 11.1 Plan de tests por criterio de aceptación (documental; sin código)

Cada criterio tiene una ruta verificable. Todos dependen de código futuro (nada de esta especificación está
implementado). Los ficheros marcados *(existe)* están hoy en `tests/` y se adaptan; los marcados *(nuevo)* son nombres
orientativos que se fijarán al implementar. La columna T-xx enlaza con la tabla de tests de contrato de L5 (§9,
COLLECTOR_ARCHITECTURE §12); los T-xx excluidos allí (T-06, T-08, T-10, T-11, T-12) no se usan.

| Criterio | Qué se verifica | Test / evidencia | T-xx | Capa | ¿Código futuro? | Tipo |
|---|---|---|---|---|---|---|
| 1 | catálogos versionados y validados; ids fuera de catálogo rechazados; producción sin `fixture`, `search.*` ni `fixture.*`; `measurement_kind` ∈ 13 valores de §7; el nativo sin `absence_semantics` (P-17); capability sin versión del catálogo de importación (P-18) | `tests/test_catalog.py` *(nuevo)*: cargar el `CatalogSet` de producción y catálogos de prueba inválidos | — | L0 (enum), L1 | sí | contrato |
| 2 | `mode` obligatorio, inmutable y en la huella; `import_metadata` si y solo si `import_export` e inmutable; `mode` ∈ `modes[]` al crear | `tests/test_acquisition.py` *(existe; hoy cubre creación, campos de identidad y huella de `Collection`, ADR-034)*, ampliado | — | L0 (modelo, huella, inmutables), L2 (`mode` ∈ `modes[]`) | sí | contrato |
| 3 | la importación genérica ingiere sin interpretar; fallos de ingesta = resultados de adquisición | `tests/test_acquisition.py` *(existe)*, ampliado con la tarea genérica y el transporte de fixtures | T-01 | L2 | sí | contrato |
| 4 | regresión del crawler nativo por equivalencia semántica (sin ids, `step_id` ni metadatos de ejecución) y registro `normalized` limpio | `tests/test_crawl_normalization.py` *(existe)*, adaptado a la comparación semántica y al driver | T-01, T-04 | L3 | sí | regresión |
| 5 | cuerpo huérfano → `unit_incomplete`; dos cuerpos candidatos → `unit_ambiguous`; resto normalizado | `tests/test_crawl_normalization.py` *(existe)*: los cuatro casos que hoy esperan `ExchangeIntegrityError` pasan a descartes, más un caso nuevo de `unit_ambiguous` | T-09 (reinterpretado), T-03 (versión de sobre desconocida → `unit_unsupported`) | L3 | sí | contrato |
| 6 | repetir es no-op (objetos, índices, registro); salida distinta con la misma versión → `IdempotencyConflictError` | `tests/test_storage_idempotency.py` *(existe, ADR-037)* + caso nuevo por el driver | T-05 | L3, L4 | sí | contrato |
| 7 | fallo del sistema a mitad → sin registro y objetos no consumibles; versiones de catálogo distintas → excepción sin registro; editar capabilities no invalida normalizers | `tests/test_normalization_driver.py` *(nuevo)*, con un store de prueba que falla a mitad y `CatalogSet` de prueba | — | L3 | sí | contrato |
| 8 | rechazo sintético (cabeceras de `example.com`): cero objetos y descartes, registro `rejected`, Collection sin cambios | test del dominio de prueba *(nuevo, §10)* | T-03 (reinterpretado) | L5 | sí | contrato |
| 9 | `acquiring`/`not_attempted` → fallo del sistema sin registro; `failed`/`complete` con cero raws (incluido un import sin ficheros) → `normalized` con cero objetos; una `partial` se normaliza con lo obtenido | `tests/test_normalization_driver.py` *(nuevo)* | T-07 (reinterpretado) | L3 | sí | contrato |
| 10 | `objects_digest` coincide con `NormalizationReader.objects_of` | test de storage *(nuevo, junto a `tests/test_storage_idempotency.py`)* | T-02 | L4 | sí | integración (driver + storage) |
| 11 | valor no vacío en un campo `mapping_unverified` → error del modelo propietario; `FieldUnavailability(mapping_unverified)` con motivo → error; `unverified_fields` registrado | `tests/test_crawl_normalization.py` *(existe; hoy cubre la validación de `unavailable` en los modelos de crawl)*, ampliado a `mapping_unverified`; normalizer y **modelo de prueba con mapa `unavailable`** en `tests/` *(nuevo)* para `unverified_fields`. **Depende de definir ese modelo de prueba al implementar L5** (ningún modelo normalizado de producción fuera del crawl tiene `unavailable`) | — | L0, L5 | sí | contrato |
| 12 | el dominio de prueba recorre importación, driver, descarte y rechazo; el extremo a extremo de la Fase 0 sigue en verde en el estado intermedio | `tests/test_vertical_slice.py` y `tests/test_provenance.py` *(existen; se adaptan, no se eliminan)* + test del dominio de prueba *(nuevo)* | T-02 | L5 | sí | integración y regresión |
| 13 | `put_normalization_index` idempotente: mismos datos → no-op; distintos → error de integridad | test de storage *(nuevo)* | T-05 | L4 | sí | contrato |
| 14 | el driver lee la Collection solo por `get_collection` y recibe el `CatalogSet` como parámetro | `tests/test_normalization_driver.py` *(nuevo)*, con un store de prueba que registra las llamadas | — | L3 | sí | contrato |
| 15 | `accepts` o `normalizer_id` del catálogo no coincidentes, o versión del catálogo de importación distinta → excepción sin registro ni objetos | `tests/test_normalization_driver.py` *(nuevo)* | — | L3 | sí | contrato |
| 16 | pytest, ruff, mypy e import-linter en verde, sin ampliar exclusiones | `tests/test_architecture.py` *(existe; ejecuta lint-imports)* + los comandos del README | — | L0–L5 (al cerrar cada capa) | sí | transversal |

Ningún criterio exige una decisión abierta. El criterio 11 tiene una dependencia de implementación (el modelo de prueba
con mapa `unavailable`), no de arquitectura.

## 12. Riesgos de retrabajo

| Riesgo | Mitigación |
|---|---|
| Diseñar `NormalizationOutcome` sin conocer al consumidor | especificación conjunta con SPEC-PIPE-002 |
| Semántica de Search en el núcleo antes de la fuente real | dominio de prueba con catálogos `fixture.*` (§10) |
| Contrato de importación que no sirva a la primera fuente real | GSC como caso de referencia en papel (§10) y dominio de prueba por la importación genérica |
| Cambiar la fórmula de la huella con datos guardados | se cambia ahora, sin datos que migrar |
| Descartes silenciosos que oculten un fallo sistemático | recuentos autoritativos, índice consultable, limitación obligatoria en el análisis y bloqueo de ausencias (P-16) |
| Leer `unavailable` como "dato ausente" | P-7 y C8 explícitos; docstring corregida en L0 |
| Consultas lentas con JSONL | índices internos (C9); revisar con ADR-032 |
| Migración del normalizer nativo y del slice de la Fase 0 | capas L3/L5 explícitas, con tests de regresión |
