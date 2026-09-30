---
STATUS: BLOCKED
TYPE: SPECIFICATION
DOMAIN: SOURCE_INTEGRATION
SOURCE: SCREAMING_FROG
IMPLEMENTATION: NOT AUTHORIZED
SPEC_ID: SPEC-SF-001
ROADMAP: 1B.3b
EVIDENCE: docs/research/SCREAMING_FROG.md
REVIEW_ROUND: 3 (completed; PD-1…PD-10 approved)
DECISIONS: ADR-036 amendment A2, ADR-038 (+ amendment A1: OD-1 V2 structure, option A), ADR-039 (OD-9, OD-12)
OD-1: SPECIFICATION AUTHORIZED (V2) — IMPLEMENTATION NOT AUTHORIZED
CRITICAL_PATH: PARKED — out of the Toolkit critical path; pending B-4, B-5 (evidence) and B-6 (user confirmation)
LAST_REVIEWED: 2026-09-30
---

# SF_INTEGRATION — Integración de Screaming Frog SEO Spider

> **Estado: BLOCKED.** Faltan decisiones de arquitectura (ADR) y verificaciones de SF 19.8 (§30).
> Mientras el estado no sea VERIFIED + AUTHORIZED (AGENTS.md §2–§3), **no se implementa nada**:
> ni collector, ni normalizer, ni `import_metadata`, ni rendering, ni cambios de modelo.
>
> Evidencia (dataset, documentación, capacidades, verificaciones, historial de rondas):
> [`docs/research/SCREAMING_FROG.md`](../research/SCREAMING_FROG.md).
>
> **Round 3 completada.** Las decisiones PD-1…PD-10 (§31) están **aprobadas** por el usuario. Las que son
> arquitectónicas están formalizadas en **ADR-036 enmienda A2** (PD-1 prefijo, PD-2, PD-3) y **ADR-038**
> (PD-5, PD-6); las demás son decisiones de esta especificación. Donde una decisión aprobada exige estructura de
> modelo aún no decidida, esa parte estaba **BLOCKED** (OD-9, OD-12); ambas quedaron **decididas en ADR-039**
> (2026-09-30). OD-1 (estructura de `import_metadata`) quedó **autorizada documentalmente** en su V2 (§34; ADR-038 A1).
>
> **Aparcada (2026-09-30):** esta integración queda **fuera del camino crítico** del Toolkit. Solo la bloquean
> evidencia empírica de SF 19.8 (B-4, B-5) y una confirmación del usuario (B-6). Ningún otro trabajo del Toolkit
> depende de ella, y nada nuevo puede exigir datos de Screaming Frog mientras siga aparcada. **Ninguna implementación
> de Screaming Frog está autorizada.**

Etiquetas (AGENTS.md §15): [F] documentación oficial consultada (describe la 24.x) · [O] dataset real 19.8 ·
[D] declarado por el usuario · [I] **inferencia** · [H] hipótesis · [VR] requiere verificación · [R] recomendación /
decisión arquitectónica propuesta. No se usa conocimiento general ni "práctica del sector" como evidencia.

Marcadores de estado:
- **DECIDED**: decidido en un ADR aceptado (se cita);
- **APPROVED**: decisión de la Round 3 aprobada por el usuario (PD-n); si es arquitectónica, se cita su ADR;
- **VERIFIED (R3)**: conclusión demostrada con la evidencia disponible (dataset, código, ADRs, documentación). No
  implica que la especificación esté en estado VERIFIED;
- **OPEN**: sin decidir; requiere `architecture-decision` o decisión del usuario;
- **BLOCKED**: depende de una verificación o decisión pendiente.

---

## 1. Purpose

Definir, antes de cualquier implementación, **qué evidencia aporta Screaming Frog (SF)** al Toolkit, **qué significa**,
**quién tiene autoridad** sobre cada concepto, **cómo entra** en la cadena Source → Collection → RawArtifact →
NORMALIZED → ANALYSIS, y **qué contexto de adquisición** hace falta para interpretarla sin inventar semántica.

El objetivo **no** es reproducir el esquema de SF. Principio: *la fuente aporta evidencia; el Toolkit define la semántica*.

## 2. Problem Statement

1. SF es la herramienta de crawl de referencia para sitios medianos y grandes (hasta ~5 M URLs con licencia [F]);
   el crawler nativo es deliberadamente ligero (ADR-035).
2. Una fila del export mezcla observaciones del sitio, transformaciones deterministas, interpretaciones de SF y
   métricas propietarias [I]. Normalizarlo columna a columna convertiría interpretaciones en hechos canónicos
   (prohibido: ADR-036 D-1h, AGENTS.md §5).
3. El export **no se describe a sí mismo** [O]: sin versión, licencia, tipo, idioma de la interfaz de SF, zona horaria, modo de crawl,
   modo de rendering, límites ni configuración de extracción.
4. La documentación describe la 24.x; el dataset es de la 19.8 [D].

## 3. Scope

Primera integración (candidata a 1B.3b, **no autorizada**): export **Internal → All**, SF **19.8**, licencia
**gratuita**, modo **Text Only** (a declarar, §24), interfaces **EN y ES**, import de un fichero local
(`import_export`). Especificados conceptualmente pero fuera de la primera integración: rendering (§22), HTML-first
(§23), exports de enlaces, datos estructurados, hreflang.

## 4. Non-Goals

- Ejecutar SF, su CLI o su scheduling desde el Toolkit.
- Importar las integraciones de SF (GSC, GA4, PSI, Majestic, Ahrefs, Moz) como datos de SF.
- Importar "Issues", salidas de IA, Accessibility, visualizaciones o Looker Studio.
- Normalizar interpretaciones, agregados o métricas de SF.
- Perseguir paridad funcional del crawler nativo con SF (ADR-035).
- Requerir licencia de pago, credenciales o servicios externos.
- Introducir `Observation`, `DataAvailability`, LangGraph, LangChain, agentes o LLMs.
- Cambiar modelos en esta especificación (cualquier cambio → `architecture-decision` + ADR).

## 5. Audit Questions

| Grupo | Pregunta | Evidencia | Fuente adecuada | Papel de SF |
|---|---|---|---|---|
| HTTP | ¿Qué estado devuelve cada URL? ¿Redirige y a dónde? ¿Declara Last-Modified? | estado, `Location`, cabeceras | crawler (nativo o SF) | observador (escala) |
| Documento | ¿Tiene título, descripción? ¿Duplicados? | textos | crawler | extractor |
| Encabezados | ¿Existe H1? ¿Cuántos H1–H6 hay? ¿En qué orden? ¿La jerarquía es coherente? | secuencia completa y ordenada de H1–H6: `HtmlDocument.headings[]` (NORMALIZED) | una fuente que dé la secuencia completa (hoy, el crawler nativo) | **ninguno con Internal → All**: `H1-1`, `H2-1`, `H2-2` quedan en RAW y no alimentan `headings[]` (ADR-036 A2.3) |
| Canonical | ¿Qué `rel=canonical` declara? | canonical + URL normalizada | crawler | extractor |
| Directivas | ¿Qué directivas declara y para qué bot? | meta robots y X-Robots-Tag atribuidas | crawler | **RAW** hasta verificar (R3-B2) |
| Indexabilidad propia | Según las directivas observadas, ¿es indexable? | estado + robots + directivas + canonical | **ANALYSIS** | ninguno directo |
| Indexación en Google | ¿Está indexada? ¿Qué canonical eligió Google? | URL Inspection / Page indexing | **GSC** | ninguno |
| Enlaces / arquitectura | ¿Quién enlaza? ¿Huérfanas? ¿Profundidad? | ocurrencias de enlace, grafo | crawler + **ANALYSIS** | exports de enlaces (fuera de la primera integración) |
| JavaScript | ¿Qué existe solo tras ejecutar JS? | original frente a renderizado | SF (pago) + ANALYSIS | único productor de DOM renderizado |
| Datos estructurados / hreflang | ¿Qué declara? ¿Válido? ¿Recíproco? | declaraciones | crawler / ANALYSIS / Google | extractor; validación TOOL-SPECIFIC |

SF **no** responde: rendimiento real (CrUX), tráfico y consultas (GSC), comportamiento (GA4), SERP y mercado
(DataForSEO), menciones externas.

## 6. Required Evidence

Primera integración: URL raw, media type, estado HTTP, versión HTTP, `Last-Modified`, momento de la observación;
primer título, primera meta description y primer canonical declarado; el contexto de §24; y el fichero completo como
RawArtifact inmutable. Directivas, redirecciones, paginación y amphtml quedan en RAW hasta §28. Las columnas de
encabezados quedan en RAW sin destino canónico en este export (§33.1).

## 7. Source Authority

| Papel de SF | Qué aporta | Autoridad | Tratamiento |
|---|---|---|---|
| **Observador de crawl** | estados, cabeceras, fechas HTTP | el servidor, visto desde el punto de observación de SF | NORMALIZED, atribuido a su Collection; nunca se fusiona con otro crawler (ADR-036 I-11) |
| **Extractor** | título, meta description, canonical; (directivas: RAW hasta verificar; columnas de encabezados: RAW, sin destino canónico en Internal → All) | el documento, extraído por SF | NORMALIZED solo con semántica verificada |
| **Intérprete** | Indexability, Link Score, legibilidad, near duplicates, posición de enlaces, validaciones | **SF** | TOOL-SPECIFIC |
| **Agregador** | columnas de GSC, GA4, PSI, link metrics | **el proveedor original** | no se importan vía SF |

Matriz entre fuentes: §32 (R3-B10).

## 8. Acquisition Model

**DECIDED** (ADR-025, ADR-033, ADR-034): `Source` = `screaming_frog` (`SourceType.SCREAMING_FROG`); modo
`import_export`; la adquisición es la **ingesta de un fichero** producido fuera del Toolkit. Capability candidata
`crawl.page_inventory` (nombre final en el catálogo, 1B.4; no bloquea).

**VERIFIED (R3-B5):** los fallos por URL dentro del crawl de SF (timeouts, bloqueos, errores) son **datos informados
por la fuente**, no `AcquisitionOutcome` de la Collection del Toolkit. El `AcquisitionOutcome` de un import solo
describe la ingesta del fichero (ADR-035 K-3 aplicado a imports).

## 9. Collection Model

**DECIDED:** una importación = una `Collection` con el ciclo de vida de ADR-034. Dos imports = dos Collections;
nunca se fusionan.

**DECIDED (ADR-038, PD-6; opción A en ADR-038 A1):**
- en un import, `Collection.status` describe la **importación del artefacto**, no la completitud del crawl de SF;
- `CoverageReport` representa **exclusivamente** la cobertura de la adquisición/ingesta (ADR-035 K-4);
- `truncation` es contexto del crawl y vive **solo** en `import_metadata` (`known` o `unknown`); **no** se copia a
  `CoverageReport.known_gaps`, y `known_gaps` no se usa para expresar incertidumbre sobre la completitud del crawl;
- la completitud del crawl **no** se infiere de `Collection.status`, del número de filas, de `truncation` ni del número
  de URLs importadas: pertenece a la futura **Coverage Analysis**.

**DECIDED (OD-9, acotado; ADR-039):** el **rechazo** de un import (esquema no identificado, §34.9; `import_metadata`
no conforme con el catálogo) es un rechazo de la **interpretación**: se decide en la normalización y se registra en un
`NormalizationOutcome` con `outcome = rejected`. La Collection no cambia: si el fichero se ingirió, queda `complete`.
Un sobre estructuralmente inválido no llega a crear la Collection. La representación de la cobertura del crawl no forma
parte de OD-9: es Coverage Analysis (futura, no bloqueante).

**Coverage Analysis (capacidad futura, no implementada):** comparar Collections con universos de referencia
(sitemap, GSC, SF…) para estimar qué quedó fuera de un crawl. Es ANALYSIS. Que una URL falte en SF **no** significa
que SF debiera haberla rastreado.

## 10. Raw Artifact Model

**DECIDED** (ADR-033, ADR-034): el CSV es un `RawArtifact` inmutable, ingerido tal cual; **todas** las columnas quedan
en el RAW físico. `original_name` se conserva pero no aporta semántica (SF-11). Si la configuración de SF se puede
exportar (V-c), sería un segundo RawArtifact de la misma Collection [R].

## 11. Dataset / Export Evidence

| Aspecto | Evidencia |
|---|---|
| Versión / licencia | SF 19.8 gratuita [D]; no consta en el export [O] |
| Ficheros | 1 export EN (194 filas) + 2 ES (194 y 197) [O] |
| Estructura | 63 columnas, UTF-8 con BOM, CRLF; ES↔EN posicional 63/63 [O] |
| Encabezados | solo `H1-1`, `H2-1`, `H2-2` (+ longitudes); sin `H1-2`, sin H3–H6 [O] |
| Estados | 193 × 200, 1 × 404; sin 3xx, 5xx, sin respuesta ni bloqueadas [O] |
| Columnas vacías | 17 al 100 % (todas las de directivas, paginación, amphtml, redirección) [O] |
| Timestamps | locales sin zona [O] |

Consecuencia [I]: ningún campo 100 % vacío tiene un solo valor observado; su formato no se puede verificar con este
dataset.

## 12. Semantic Classification

### 12.1 Distribución (Round 3, APPROVED)

**9 NORMALIZED · 16 RAW · 7 ANALYSIS · 15 TOOL-SPECIFIC · 16 NOT NEEDED = 63.**

Cambios frente a la Round 2 (20 / 5 / 7 / 15 / 16):
- **H1-1, H2-1, H2-2:** NORMALIZED → **RAW** (PD-1; ADR-036 A2.3). El concepto canónico es
  `HtmlDocument.headings[]` (NORMALIZED: estructura H1–H6 completa y ordenada). Estas columnas son proyecciones
  parciales del export, no entidades semánticas ni estructurales propias, y no garantizan la secuencia completa y
  ordenada, así que no se mapean a `headings[]`.
- **X-Robots-Tag 1, Meta Refresh 1, rel="next" 1, rel="prev" 1, HTTP rel="next" 1, HTTP rel="prev" 1, amphtml Link
  Element, Redirect URL:** NORMALIZED (condicional) → **RAW** hasta verificar semántica, condiciones de extracción y
  representación de la ausencia (PD-9). Son **candidatas** a NORMALIZED; destino en §13.3.

Significado aplicado a una columna de SF:
- **NORMALIZED** = se mapea a un campo canónico;
- **RAW** = evidencia **útil y conservada**, cuya semántica canónica aún no está demostrada. RAW **no** significa "no
  útil": puede alimentar análisis posteriores y pasar a NORMALIZED cuando se verifique;
- **ANALYSIS** = el **concepto** lo calcula el Toolkit y el valor de SF no se consume como hecho;
- **TOOL-SPECIFIC** = interpretación o métrica propia de SF;
- **NOT NEEDED** = derivable, redundante o sin papel justificado en la auditoría. Es la **única** categoría que expresa
  "sin uso previsto".

Salvo NORMALIZED, el valor vive solo en el RAW físico (coherente con ADR-036 D-1f; confirmación de D-1f: OD-7).

### 12.2 Tabla de las 63 columnas

Confianza: **alta** (evidencia [O] y [F] coherentes o derivación verificada), **media** (depende de una condición o
de [F] 24.x sin contraste en 19.8), **baja** (sin valor observado o semántica solo por nombre).

| # | Columna | Categoría | Evidencia | Autoridad | Confianza | Pregunta abierta |
|---|---|---|---|---|---|---|
| 0 | Address | NORMALIZED | [O] 194 URLs absolutas | el sitio vía SF | alta | V9: relación con `URL Encoded Address` en URLs no ASCII |
| 1 | Content Type | NORMALIZED | [O] valores de cabecera | el servidor | alta | — |
| 2 | Status Code | NORMALIZED | [O] 200/404; [F] pestaña Response Codes | el servidor | alta | V3: código `0` y filas sin respuesta |
| 3 | Status | NOT NEEDED | [O] coincide con el código 194/194; en inglés también en ES (SF-6) | SF o servidor [VR] | media | V-d: ¿frase recibida o texto de SF? Si recibida → candidata a `reason_phrase` |
| 4 | Indexability | TOOL-SPECIFIC | [F] veredicto de SF; [O] JS 200 → `Indexable` | SF | alta | — |
| 5 | Indexability Status | TOOL-SPECIFIC | [F] motivo según SF; [O] `Client Error` en el 404 | SF | alta | — |
| 6 | Title 1 | NORMALIZED | [O] 192 valores; [F] pestaña Page Titles con filtro "multiple" | el documento vía SF | media | V7 (`Title 2`); V-n (vacío frente a ausente); ausencia → §19 |
| 7 | Title 1 Length | NOT NEEDED | [O] = `len()` 194/194 | derivado | alta | — |
| 8 | Title 1 Pixel Width | TOOL-SPECIFIC | [O] entero; modelo tipográfico de SF | SF | alta | — |
| 9 | Meta Description 1 | NORMALIZED | [O] 182 valores; [F] pestaña Meta Description | el documento vía SF | media | V7; V-n; ausencia → §19 |
| 10 | Meta Description 1 Length | NOT NEEDED | [O] = `len()` 194/194 | derivado | alta | — |
| 11 | Meta Description 1 Pixel Width | TOOL-SPECIFIC | [O] | SF | alta | — |
| 12 | Meta Keywords 1 | NOT NEEDED | [O] vacía; [F] ignorada por los buscadores principales | el documento vía SF | alta | — |
| 13 | Meta Keywords 1 Length | NOT NEEDED | [O] derivable | derivado | alta | — |
| 14 | H1-1 | **RAW** (proyección parcial; no es entidad propia) | [O] primeras apariciones por columna; [F] pestaña h1 analiza "first h1" | el documento vía SF | alta (para no mapear a `headings[]`) | PD-1; ADR-036 A2.3; V7 (`H1-2`) |
| 15 | H1-1 Length | NOT NEEDED | [O] derivable | derivado | alta | — |
| 16 | H2-1 | **RAW** (proyección parcial; no es entidad propia) | [O] | el documento vía SF | alta (para no mapear a `headings[]`) | PD-1; ADR-036 A2.3 |
| 17 | H2-1 Length | NOT NEEDED | [O] | derivado | alta | — |
| 18 | H2-2 | **RAW** (proyección parcial; no es entidad propia) | [O] repite a H2-1 en 2 filas | el documento vía SF | alta (para no mapear a `headings[]`) | PD-1; ADR-036 A2.3 |
| 19 | H2-2 Length | NOT NEEDED | [O] | derivado | alta | — |
| 20 | Meta Robots 1 | RAW | [F] directivas encontradas, sin bot; [O] vacía | el documento vía SF | alta (para no mapear) | V-b, V-e |
| 21 | X-Robots-Tag 1 | **RAW** | [F] directivas de la cabecera; [O] vacía | el servidor vía SF | baja (sin valores) | V-b, V-f, V7 → candidata NORMALIZED |
| 22 | Meta Refresh 1 | **RAW** | [O] vacía; sin definición [F] consultada | el documento vía SF | baja | V-b, V-f → candidata NORMALIZED |
| 23 | Canonical Link Element 1 | NORMALIZED | [O] 192 absolutas y autorreferenciales; [F] pestaña Canonicals | el documento vía SF | media | V7; ausencia → §19 |
| 24 | rel="next" 1 | **RAW** | [F] pestaña Pagination; [O] vacía | el documento vía SF | baja | V-b, V7 → candidata NORMALIZED |
| 25 | rel="prev" 1 | **RAW** | idem | el documento vía SF | baja | idem |
| 26 | HTTP rel="next" 1 | **RAW** | [O] vacía; semántica solo por nombre | el servidor vía SF | baja | V-b, V7 → candidata NORMALIZED |
| 27 | HTTP rel="prev" 1 | **RAW** | idem | el servidor vía SF | baja | idem |
| 28 | amphtml Link Element | **RAW** | [O] vacía; semántica solo por nombre | el documento vía SF | baja | V-b → candidata NORMALIZED |
| 29 | Size (bytes) | RAW | [F] Content-Length (24.x) frente a [O] Size ≫ Transferred | contradictoria | alta (para no mapear) | V-a (R3-B7) |
| 30 | Transferred (bytes) | RAW | [F] bytes transferidos; [O] volátil | el transporte de SF | alta (para no mapear) | V-a |
| 31 | Word Count | TOOL-SPECIFIC | [F] definición; [O] 0 en la fila JS | SF | alta | — |
| 32 | Sentence Count | TOOL-SPECIFIC | [O] | SF | alta | — |
| 33 | Average Words Per Sentence | NOT NEEDED | [O] derivable 192/192 | derivado | alta | — |
| 34 | Flesch Reading Ease Score | TOOL-SPECIFIC | [O] | SF | alta | adaptación de la fórmula al idioma del contenido [VR] (no depende de `ui_language`; irrelevante para la categoría) |
| 35 | Readability | NOT NEEDED | [F] banda de Flesch; [O] rangos coherentes | derivado | alta | — |
| 36 | Text Ratio | TOOL-SPECIFIC | [F] fórmula; [O] | SF | alta | — |
| 37 | Crawl Depth | ANALYSIS | [F] clics desde la página inicial; [O] 0/1/2 | el grafo del crawl de SF | alta | V6; PD-8 (R3-B8) |
| 38 | Folder Depth | NOT NEEDED | [F]; [O] derivable 194/194 | derivado | alta | — |
| 39 | Link Score | TOOL-SPECIFIC | [F] métrica propietaria; [O] vacía | SF | alta | — |
| 40 | Inlinks | ANALYSIS | [F] definición; [O] ≥ Unique Inlinks | el grafo del crawl | alta | — |
| 41 | Unique Inlinks | ANALYSIS | [F]; [O] | idem | alta | — |
| 42 | Unique JS Inlinks | NOT NEEDED (condicional) | [O] 0 en todas | — | media | depende de `rendering_mode` = Text Only (§24) |
| 43 | % of Total | NOT NEEDED | [F] definición; [O] derivable 194/194 | derivado | alta | — |
| 44 | Outlinks | ANALYSIS | [O] | el grafo del crawl | alta | — |
| 45 | Unique Outlinks | ANALYSIS | [O] | idem | alta | — |
| 46 | Unique JS Outlinks | NOT NEEDED (condicional) | [O] | — | media | como #42 |
| 47 | External Outlinks | ANALYSIS | [O] | idem | alta | — |
| 48 | Unique External Outlinks | ANALYSIS | [O] | idem | alta | — |
| 49 | Unique External JS Outlinks | NOT NEEDED (condicional) | [O] | — | media | como #42 |
| 50 | Closest Similarity Match | TOOL-SPECIFIC | [F] minhash; [O] vacía | SF | alta | — |
| 51 | No. Near Duplicates | TOOL-SPECIFIC | [F]; [O] vacía | SF | alta | — |
| 52 | Spelling Errors | TOOL-SPECIFIC | [F]; [O] vacía | SF | alta | — |
| 53 | Grammar Errors | TOOL-SPECIFIC | [F]; [O] vacía | SF | alta | — |
| 54 | Hash | TOOL-SPECIFIC | [F] MD5 para duplicados exactos (24.x); [O] hex sin ceros, volátil | SF | alta | algoritmo en 19.8 [VR] (irrelevante para la categoría) |
| 55 | Response Time | RAW | [F] segundos; [O] volátil | el transporte de SF | alta (para no mapear) | — |
| 56 | Last Modified | NORMALIZED | [F] vacía si el servidor no la envía; [O] fechas HTTP; vacía en JS y 404 | el servidor | media | la regla [F] es de la 24.x; en 19.8 [VR] |
| 57 | Redirect URL | **RAW** | [O] vacía (sin redirecciones); [F] solo `Redirect Type` definido | el servidor vía SF | baja | V5 → candidata NORMALIZED con `Redirect Type = HTTP Redirect` |
| 58 | Redirect Type | TOOL-SPECIFIC | [F] 4 valores; [O] vacía | SF | alta | — |
| 59 | Cookies | NOT NEEDED | [O] vacía; sin pregunta de auditoría | — | alta | — |
| 60 | HTTP Version | NORMALIZED | [O] `1.1` ×194 | el intercambio (cliente de SF + servidor) | media | refleja también la capacidad del cliente de SF [I] |
| 61 | URL Encoded Address | RAW | [O] = Address 194/194 | el sitio vía SF | media | V9 |
| 62 | Crawl Timestamp | NORMALIZED (**BLOCKED**) | [O] fecha y hora locales sin zona; ventana de 24 s | el contexto de adquisición de SF | media | zona horaria obligatoria (§24); momento exacto (petición/respuesta) [VR] |

## 13. Canonicalization Rules

### 13.1 Reglas (APPROVED, normativas para una implementación futura)

1. **Concepto, no columna:** concepto = evidencia + semántica + autoridad + reproducibilidad (AGENTS.md §7).
2. **Sin interpretaciones:** nada de TOOL-SPECIFIC, ANALYSIS o NOT NEEDED en campos NORMALIZED (ADR-036 D-1h, I-8).
3. **Prefijo:** una lista `source_truncated` debe ser un **prefijo en orden documental** de la lista completa
   (consecuencia de ADR-036 I-14). Si la fuente no garantiza ese orden, no se mapea (R3-B1).
4. **Sin semántica por nombre:** una columna sin valores observados y sin definición documentada no se normaliza.
5. **URL:** `Address` = URL raw; URL normalizada = `normalize_url(Address)`; canonical = solo `rel=canonical`
   (ADR-036 D-1i). Toda URL de una columna se guarda como `UrlReference(raw = valor de SF, url = normalize_url(raw, Address))`.
6. **Selector, no hecho:** `Redirect Type` solo decide si `Redirect URL` es un `Location` HTTP.
7. **Esquema de export verificado:** el nombre de las columnas y el formato de los valores se interpretan según el
   **esquema de export verificado** identificado por su juego de cabeceras (§34.9). Solo existen hoy los esquemas
   19.8 Internal → All EN y ES. En los exports 19.8 EN/ES analizados para V1 se observó que la variante de interfaz
   cambia las cabeceras, el separador decimal de 5 columnas y los valores de 3 columnas (§34.10). Esto no se asume
   para otras versiones, idiomas, exports, máquinas ni locales. Un esquema no identificado → rechazo (§34.9, §21).
8. **Fechas:** `Last Modified` con formato de fecha HTTP; `Crawl Timestamp` solo con zona horaria declarada.
9. **Equivalencia entre fuentes:** solo bajo ADR-036 I-14.
10. **Contexto de la herramienta ≠ hechos del documento ≠ análisis (AUTHORIZED, §34.3):** el contexto con el que SF
    produjo el export (versión, tipo, `ui_language`, configuración) nunca se usa como evidencia de lo que es la página.
    En concreto, `ui_language` (idioma de la interfaz/export de SF) **no** es el idioma de la web ni del documento.

### 13.2 Mapeo de la primera integración (NORMALIZED, no autorizado)

| Columna | Modelo · campo | Transformación | Ausencia (celda vacía) |
|---|---|---|---|
| Address | `CrawlResource.url_raw`, `url` | `normalize_url`; `None` → error de integridad de la fila | no aplica (siempre presente [O]) |
| Content Type | `HttpResponseFacts.media_type`, `charset` | `parse_content_type` | §19 |
| Status Code | `HttpResponseFacts.status_code` | entero ≥ 100; `0` → §13.4 | — |
| HTTP Version | `HttpResponseFacts.http_version` | `1.1` → `HTTP/1.1` | — |
| Last Modified | `HttpResponseFacts.last_modified_raw`, `last_modified` | fecha HTTP | ausencia observada según [F] (24.x); en 19.8 [VR] |
| Crawl Timestamp | `CrawlResource.observed_at` | local + zona declarada → UTC | — (**BLOCKED** sin zona) |
| Title 1 | `HtmlDocument.titles` | `[texto]` + `source_truncated` | §19 (V-n, configuración) |
| Meta Description 1 | `HtmlDocument.meta_descriptions` | idem | idem |
| Canonical Link Element 1 | `HtmlDocument.canonicals` | `[UrlReference]` + `source_truncated` | idem |

Campos del modelo **no provistos** por Internal → All (declarados `not_supported`): `response.reason_phrase` (hasta
V-d), `response.content_encoding`, `response.body_sha256`, `response.body_size` (R3-B7), `response.body_truncated`,
`discovery_depth` (R3-B8), `headings` (R3-B1), `hreflang`, `links`, `html_lang` (Internal → All no trae `<html lang>` [O]; nunca se rellena con `ui_language`, §34.3), `base_href`.

Sobre `headings` = `not_supported`: `HtmlDocument.headings[]` es NORMALIZED y representa la estructura canónica
H1–H6 del documento (todos los encabezados, en orden documental, con nivel y texto). Internal → All **no** provee esa
secuencia completa y ordenada, así que para este export el campo es `not_supported` (ADR-036 A2.3). `H1-1`, `H2-1` y
`H2-2` se conservan en RAW como evidencia trazable, pero no son entidades semánticas ni estructurales independientes
y no se mapean a `headings[]` ni a ningún otro concepto canónico (PD-1).

Campos con evidencia en RAW pero **mapeo no verificado** (PD-9): `response.x_robots_tag`, `response.location`,
`response.link_header`, `meta_robots`, `meta_refresh`, `rel_next`, `rel_prev`, `amphtml`. Es un **estado de
verificación/mapeo, no de ausencia** (ADR-036 A2.2): no se declaran `not_available` ni `not_supported`. Su
representación en los objetos normalizados está **decidida en ADR-039**: el campo va en `unavailable` como
`mapping_unverified`, con valor vacío, y el RAW conserva la celda (no implementado).

### 13.3 Destino de las candidatas a NORMALIZED (tras verificación)

| Columna | Destino | Condición para mapear |
|---|---|---|
| X-Robots-Tag 1 | `HttpResponseFacts.x_robots_tag` (`RobotsDirectives` con `bot`) | V-f (formato y prefijo de bot), V7 (varias cabeceras), V-b (extracción activa por defecto o declarada) |
| Meta Refresh 1 | `HtmlDocument.meta_refresh` (`content` tal cual) | V-f (¿atributo `content` literal?), V-b |
| Redirect URL | `HttpResponseFacts.location_raw`, `location` | V5; solo si `Redirect Type = HTTP Redirect` |
| rel="next"/"prev" 1 | `HtmlDocument.rel_next`, `rel_prev` | V-b, V7 |
| HTTP rel="next"/"prev" 1 | `HttpResponseFacts.link_header` (`LinkHeaderEntry` con `rel`) | V-b, V7 |
| amphtml Link Element | `HtmlDocument.amphtml` | V-b |

### 13.4 Matriz de comportamiento por tipo de respuesta (PD-4, APPROVED)

Cuatro capas que no se mezclan:
- **HTTP response** = lo que el servidor contestó (`HttpResponseFacts`);
- **Document representation** = si existe una representación HTML extraída (`HtmlDocument`, `document_status`);
- **Acquisition outcome** = cómo terminó **nuestra** adquisición (`AcquisitionOutcome`, `CoverageReport`);
- **Normalization outcome** = qué objetos produce el normalizer.

**Crawler nativo (DECIDED, ADR-035 / ADR-036, implementado):**

| Caso | HTTP response | Documento | Acquisition outcome | Normalization outcome |
|---|---|---|---|---|
| 200 HTML | `status_code=200` | `extracted` | unidad obtenida | `CrawlResource` + `HtmlDocument` |
| 404 HTML con cuerpo | `404` | `extracted` (D-1j: no depende del estado) | unidad obtenida | `CrawlResource` + `HtmlDocument` |
| 500 HTML con cuerpo | `500` | `extracted` | unidad obtenida | `CrawlResource` + `HtmlDocument` |
| 301 / 302 | `3xx` + `location` | `extracted` si hay cuerpo HTML declarado; si no, `no_body` / `not_html` | unidad obtenida; `Location` encolado | `CrawlResource` (+ documento si procede) |
| timeout | — | — | `failed_units` (`timeout`) | ningún objeto (I-6) |
| robots disallowed | — | — | `skipped_units` (`robots_disallowed`) | ningún objeto (I-6) |
| fallo de transporte (DNS, conexión, TLS) | — | — | `failed_units` (`source_unavailable`) | ningún objeto (I-6) |

**Screaming Frog (APPROVED como principio; los casos no observados están BLOCKED):**

| Caso | HTTP response | Documento | Acquisition outcome (import) | Normalization outcome | Evidencia |
|---|---|---|---|---|---|
| 200 HTML con columnas de documento | `status_code=200` | `extracted` | ingesta del fichero | `CrawlResource` + `HtmlDocument` | [O] 192 filas |
| 200 no HTML | `200` | `not_html` | idem | `CrawlResource` | [O] fila JS |
| 404 HTML sin columnas de documento | `404` | **BLOCKED** (V1): `not_supported` si SF nunca aporta representación para esa fila; `extracted` con ausencias si la aporta vacía | idem | `CrawlResource` (+ ¿documento?) | [O] 1 fila: sin textos, `Size`=0, `Transferred`=0 |
| 404 / 500 HTML con columnas de documento | `4xx/5xx` | `extracted` (la representación existe aunque el estado no sea 2xx) | idem | `CrawlResource` + `HtmlDocument` | [VR] V1: no observado |
| 301 / 302 | `3xx` + `location` solo si V5 lo verifica | BLOCKED (V1, V5) | idem | `CrawlResource` | [VR] no observado |
| timeout / sin respuesta | `response=None`, `no_response` = motivo informado por SF | `no_body` o `not_supported` (validador del modelo) | **no** es un fallo de nuestra adquisición | `CrawlResource` informado por la fuente (I-6) | [VR] V3 |
| bloqueada por robots | `response=None`, `no_response` = motivo informado | `not_supported` | idem | `CrawlResource` informado por la fuente, **si** SF la exporta | [VR] V4 |
| fallo de transporte | como timeout | idem | idem | idem | [VR] V3 |

Regla: el documento depende de la **representación**, nunca del código de estado (ADR-036 I-4). "HTTP ≠ 200" no
implica "sin documento".

## 14. RAW Data

16 columnas solo en RAW: `H1-1`, `H2-1`, `H2-2`, `Meta Robots 1`, `X-Robots-Tag 1`, `Meta Refresh 1`, `rel="next" 1`,
`rel="prev" 1`, `HTTP rel="next" 1`, `HTTP rel="prev" 1`, `amphtml Link Element`, `Size (bytes)`,
`Transferred (bytes)`, `Response Time`, `Redirect URL`, `URL Encoded Address`. Además, el fichero entero es el RawArtifact.

RAW **no** equivale a "no útil": estas columnas se conservan porque son evidencia trazable. Hay dos casos distintos:
- **directivas, redirecciones, paginación y amphtml:** candidatas a NORMALIZED cuando se verifique su semántica
  (§13.3);
- **`H1-1`, `H2-1`, `H2-2`:** proyecciones parciales de la estructura de encabezados. No son candidatas a un concepto
  propio: el único concepto canónico es `HtmlDocument.headings[]`, y este export no permite construirlo (§33.1).

## 15. NORMALIZED Data

9 columnas (§13.2). Todas encajan en `CrawlResource`, `HttpResponseFacts` y `HtmlDocument` de la 1B.3a **sin cambios
de modelo** [O: campos verificados en `models/crawl.py`]. La ausencia de las celdas vacías depende de §19.

## 16. ANALYSIS Data

Conceptos calculados por el Toolkit en un Run: profundidad de clics, enlaces entrantes/salientes/únicos/externos
(7 columnas de SF de referencia), indexabilidad propia según directivas, duplicados de texto, reciprocidad de
hreflang, diferencias raw/renderizado. Los agregados de SF solo se reconstruyen con el conjunto completo de enlaces
del mismo crawl y la misma política; Internal → All no trae enlaces individuales [O]. `LinkEdge` no se persiste
(ADR-036).

Capacidades de análisis **futuras, no implementadas**:
- auditoría de encabezados: **existencia, cantidad, orden y jerarquía** de H1–H6, calculada sobre
  `HtmlDocument.headings[]` (NORMALIZED) de cualquier fuente que aporte la secuencia completa y ordenada (hoy, el
  crawler nativo). No se calcula a partir de `H1-1`, `H2-1`, `H2-2`. Si una fuente futura de SF (p. ej. Page Source,
  §23) aportara esa secuencia, podría alimentar `headings[]` tras su propia verificación;
- **Coverage Analysis**: comparar Collections con universos de referencia (sitemap, GSC, SF) (ADR-038, PD-6).

## 17. TOOL-SPECIFIC Data

15 columnas: `Indexability`, `Indexability Status`, `Title 1 Pixel Width`, `Meta Description 1 Pixel Width`,
`Word Count`, `Sentence Count`, `Flesch Reading Ease Score`, `Text Ratio`, `Link Score`, `Closest Similarity Match`,
`No. Near Duplicates`, `Spelling Errors`, `Grammar Errors`, `Hash`, `Redirect Type`. Quedan en RAW atribuidas a SF.

## 18. NOT NEEDED Data

16 columnas: `Status`, las 6 longitudes, `Meta Keywords 1`, `Average Words Per Sentence`, `Readability`,
`Folder Depth`, `Unique JS Inlinks`, `% of Total`, `Unique JS Outlinks`, `Unique External JS Outlinks`, `Cookies`.
`Status` y las tres JS son condicionales (V-d; `rendering_mode`).

## 19. Absence / Unavailability Semantics (R3-B3)

### 19.1 Taxonomía

| Estado | Significado | Representación actual | Estado |
|---|---|---|---|
| `observed_absence` | la fuente miró, con capacidad y configuración conocidas, y el elemento **no existe** | campo **fuera** de `unavailable` con `None` / `[]` (ADR-036 D-1e) | DECIDED |
| `observed_empty` | el elemento **existe** y su valor es vacío (`<title></title>`, `<h1></h1>`) | es un **valor**, no un estado: `""` / `Heading(level, "")` (el extractor nativo los conserva) | DECIDED (nativo); SF: **BLOCKED** (V-n: una celda vacía no distingue ausente de vacío) |
| `not_available` | la fuente puede dar el dato, pero esta adquisición no permite conocer el valor completo | `FieldUnavailability(not_available, reason)`; escalar `None`, lista = cota inferior | DECIDED |
| `not_supported` | esta fuente (o este export) **no provee** el dato con la semántica canónica | `FieldUnavailability(not_supported)`; valor vacío obligatorio | DECIDED |
| `feature_disabled` | **motivo** de `not_available`: la extracción estaba **desactivada** según una configuración **conocida** | `not_available(feature_disabled)` | DECIDED (vocabulario); aplicable solo con configuración conocida |
| `configuration_unknown` | **motivo** de `not_available`: no se sabe si la extracción estaba activa | `not_available(configuration_unknown)` | **DECIDED** (ADR-036 A2.1, PD-2); **no implementado** (el enum del código aún no lo tiene) |

Fuera de la taxonomía de ausencia (ADR-036 A2.2): **mapeo no verificado** = la fuente dio el dato y está en el RAW,
pero su correspondencia canónica no está demostrada. Es un estado de **verificación/mapeo**; no se representa con
`not_available` ni con `not_supported`. Representación: **`mapping_unverified`**, tercer nivel de `Unavailability`
(ADR-039; valor vacío obligatorio, sin motivo; no implementado).

Reglas de no sustitución:
- `feature_disabled` **no** sustituye a `configuration_unknown`: afirmaría una configuración que no se conoce.
- `not_supported` **no** sustituye a `configuration_unknown`: SF sí puede dar esos campos.
- `observed_absence` **no** sustituye a nada sin configuración conocida (G2).
- `observed_empty` **no** es un estado de disponibilidad: si la fuente no distingue vacío de ausente, ninguna de las dos
  lecturas es autoritativa.
- `DataAvailability` (ADR-028) sigue diferida; esta taxonomía es la de ADR-036 D-1e, no la sustituye.

### 19.2 Conflictos resueltos

`SOURCE_INVENTORY.md` SF-8 y `COLLECTOR_ARCHITECTURE.md` §6.3 regla 5 presuponían configuración conocida; ya remiten
aquí. La regla 5 de ADR-028 ("celda vacía ≠ ausencia") es coherente con esta taxonomía.

### 19.3 Regla mientras no se implemente ADR-036 A2

`configuration_unknown` está decidido pero no existe en el código. Ninguna implementación puede usar `feature_disabled`,
`not_supported` ni ausencia observada en su lugar.

### 19.4 Decisiones de ausencia

- **PD-2 (APPROVED, ADR-036 A2.1):** `configuration_unknown` es un **motivo** de `not_available` (no un nivel nuevo).
  Un campo NORMALIZED con celda vacía y configuración de extracción desconocida se declara
  `not_available(configuration_unknown)`; un valor presente sigue siendo evidencia positiva (en listas, cota inferior
  en orden documental, A2.3).
- **OD-12 (DECIDED, ADR-039):** el estado "mapeo no verificado" (§13.2) se representa con el nivel
  `mapping_unverified` (valor vacío). No es ausencia. No implementado.
- **V-n (BLOCKED):** si SF no distingue elemento vacío de ausente, la celda vacía de `Title 1`, `Meta Description 1`
  y `Canonical Link Element 1` no es ausencia observada ni siquiera con configuración conocida, y ningún valor
  actual de la taxonomía lo describe. No se resuelve por inferencia.

## 20. Provenance

**DECIDED** (ADR-026, ADR-033, ADR-034, ADR-036 I-3/I-12, ADR-037): provenance de adquisición (`run_id = None`),
identidad determinista, `put_idempotent`. Especificado [R]: localizador `row:<n>`; `TransformationStep.parameters`
con versión del mapeo, esquema de export identificado (y su `ui_language`, que no es el idioma de la web) y huella de
cabeceras; el `import_metadata` se cita mediante una huella determinista del sobre y la versión del catálogo en
`TransformationStep.parameters` (§34.5, ADR-038 A1).

## 21. Versioning

- **Observado en 19.8** [O]: §11 y §12.
- **Documentado en 24.x** [F]: definiciones y capacidades del dossier; solo valen para la 19.8 donde el dataset es
  coherente con ellas. Donde chocan (Size), manda la 19.8.
- **Pendiente en 19.8** [VR]: §28.

Reglas: la versión del dataset prima; el mapeo se versiona por **esquema de export verificado** (versión de SF · tipo
de export · variante de cabeceras); un esquema no identificado se rechaza (§34.9); las funciones posteriores a la 19.8 no se presuponen; un export 24.x
requiere V-m.

## 22. Rendering Model (R3-B4)

### 22.1 Conceptos

| Concepto | Definición | Capa |
|---|---|---|
| Representación HTTP raw | bytes del cuerpo tal como los sirvió el servidor | RAW (adquisición) |
| HTML estático / original | documento extraído de la representación raw (`render_mode = raw_html`) | NORMALIZED (`HtmlDocument`) |
| Ejecución de render | proceso con entradas propias (motor y versión, timeout, viewport, UA, subrecursos, momento) y resultado (completado / timeout / fallo) | contexto de adquisición |
| DOM renderizado | serialización del DOM tras ejecutar JS | RAW como artefacto; NORMALIZED como `HtmlDocument` con `render_mode = rendered_dom` |
| Recursos descubiertos / bloqueados | subrecursos pedidos o bloqueados durante el render | contexto de adquisición / RAW; modelo OPEN |
| Enlaces y contenido renderizados | `Link` / textos de un documento renderizado | NORMALIZED dentro de su `HtmlDocument` |
| Señales de runtime / consola | errores JS | RAW; modelo OPEN; 19.8 [VR] (V-j) |
| Diferencias raw / renderizado | contenido o enlaces que solo existen tras JS | ANALYSIS |
| Pestaña JavaScript de SF | clasificación propia de esas diferencias | TOOL-SPECIFIC |

### 22.2 Análisis de cardinalidad

- **¿Un recurso puede producir más de una representación HTML válida? Sí [I].** La misma respuesta HTTP produce el HTML
  original y, si se ejecuta JS, un DOM renderizado; dos ejecuciones con distinta configuración pueden producir DOM
  distintos. [F] SF ofrece "Store HTML" y "Store Rendered HTML" por separado.
- **¿HTML estático y DOM renderizado son objetos distintos? Sí [I].** Tienen distinta procedencia (el renderizado
  depende de una ejecución con entradas propias) y pueden diferir en contenido y enlaces; confundirlos rompería
  ADR-036 I-14 (mismo `render_mode` para comparar).
- **¿`HtmlDocument` representa una representación concreta? Sí [O]:** ya tiene `render_mode` obligatorio.
- **¿La cardinalidad actual es insuficiente? Sí para rendering, no para la primera integración [O].**
  `document_id_for(resource_id)` impone como máximo un documento por recurso, sin `render_mode` en la identidad.
  Para SF 19.8 gratuita en modo Text Only hay exactamente una representación (`raw_html`), así que 0..1 basta
  **siempre que `rendering_mode` se declare** (§24).

### 22.3 Decisión (PD-3, APPROVED, ADR-036 A2.4; no bloquea la primera integración)

Decidido:
- para la primera integración Text Only, **0..1 `HtmlDocument` por recurso es suficiente**; el modelo **no** cambia;
- `HtmlDocument` = **una representación concreta** de un recurso;
- en el futuro, `raw_html` y `rendered_dom` deberán distinguirse, y cada representación renderizada se vinculará a su
  **ejecución/contexto de rendering**;
- no se implementa rendering.

Orientación para el futuro ADR de rendering (OD-5; **no decidida**):
- como máximo un documento `raw_html` por recurso, conservando su identidad actual (`document_id_for(resource_id)`)
  para no cambiar ids persistidos; 0..N documentos `rendered_dom` con un discriminador de ejecución en su identidad;
- el contexto de ejecución de render como contexto de adquisición (como el sobre HTTP);
- alternativas a evaluar entonces: un `CrawlResource` por representación, o un tipo `RenderedDocument` aparte.

## 23. HTML-first Hypothesis

**HYPOTHESIS [H].** No es un principio arquitectónico.

> *Screaming Frog podría utilizarse como motor de adquisición a escala que proporciona HTML/evidencia raw, mientras el
> Toolkit mantiene la semántica y el análisis.*

| Aspecto | Contenido |
|---|---|
| A favor | [F] "All Page Source", "Store HTML", "Store Rendered HTML", "All HTTP Response Headers"; [F] escala ~5 M URLs con licencia; [I] con cuerpos y cabeceras el Toolkit aplicaría su extracción (`web.html`) con la misma semántica que el nativo; [O] las columnas mezclan observación e interpretación y dejan campos sin verificar (R3-B1, R3-B2) |
| Falta | formato real de Page Source y separación original/renderizado (V-h); licencia necesaria; cabeceras completas en 19.8; si el cuerpo es byte-exacto o re-serializado; volumen; emparejamiento URL ↔ cuerpo ↔ cabeceras |
| Verificación | sitio controlado con SF 19.8 exportando Page Source y Response Headers; comparación byte a byte con el crawler nativo; medición de tamaño y emparejamiento |
| Si se confirma | fases posteriores importarían cuerpos y cabeceras como RAW y reutilizarían la extracción propia; las columnas pasarían a evidencia secundaria; haría falta una regla de emparejamiento de artefactos (como ADR-036 D-1d) |
| Si se rechaza | la integración sigue por columnas, con su dependencia de versión y configuración |

## 24. Configuration / import_metadata (R3-B6)

**Principios DECIDED (ADR-038, PD-5); estructura AUTHORIZED documentalmente (OD-1 V2, §34; ADR-038 A1).**
No se implementa. **El catálogo vigente es §34.2**; §24.2 es el resumen de PD-5, ya alineado con V2.

> **OD-1 V2 (AUTHORIZED, especificación): §34.** Estructura = sobre genérico + catálogo SF Internal → All V1.
> `ui_language` (idioma de la interfaz/export de SF) **no** es una entrada declarada: se deriva del RAW al identificar
> el esquema del export (§34.9) y no es el idioma de la web ni del documento (§34.3).

### 24.1 Campo obligatorio frente a valor conocido obligatorio (PD-5, ADR-038)

- **Campo obligatorio:** debe estar **presente** en el `import_metadata`. Su valor puede ser `unknown` si la tabla lo
  permite. **Omitirlo invalida el import**: omitir ≠ `unknown` (un `unknown` es una declaración explícita de
  ignorancia con consecuencias definidas; una omisión no dice nada).
- **Valor conocido obligatorio:** el campo debe estar presente **y** tener un valor distinto de `unknown`.
- **Opcional:** puede omitirse; su omisión solo significa "no registrado" y no tiene consecuencias interpretativas.
- **`unknown` ≠ `false`:** una opción de configuración desconocida nunca se registra como desactivada.
- Toda entrada `known` registra su **base**: `declared` (lo afirma el operador) o `artifact_verified` (lo establece un
  artefacto de la misma Collection). `known` ≠ verificado (§34.2). Lo derivable del RAW no es una entrada (§34.4).

### 24.2 Campos

| Campo | Presencia | ¿Valor conocido obligatorio? | Reproducibilidad | Si es `unknown` |
|---|---|---|---|---|
| versión de SF | obligatorio | **sí** | necesaria | — (rechazo) |
| tipo de export | obligatorio | **sí** (+ contraste con la huella de cabeceras) | necesaria | — (rechazo) |
| zona horaria del crawl | obligatorio | **sí** | necesaria | — (rechazo: no hay `observed_at`) |
| modo de rendering | obligatorio | **sí** | necesaria | — (rechazo: `render_mode` es obligatorio en `HtmlDocument` y ningún `document_status` expresa "representación desconocida") |
| configuración de extracción | obligatorio | no | necesaria | campos afectados `not_available(configuration_unknown)` (ADR-036 A2.1) |
| configuración de robots | obligatorio | no | necesaria | la cobertura del crawl no es interpretable (queda para Coverage Analysis); **no** va a `CoverageReport` |
| modo de crawl (Spider / List) | obligatorio | no | necesaria para ANALYSIS | profundidad y agregados no interpretables |
| límite de URLs | obligatorio | no | necesaria | no se infiere de la licencia; queda `unknown` en `import_metadata` |
| truncado (¿se alcanzó el límite?) | obligatorio | no | necesaria | queda `unknown` **solo** en `import_metadata`; nunca `truncated = false` ni copia a `CoverageReport.known_gaps` (ADR-038 A1) |
| licencia (free / paid) | obligatorio | no | necesaria para interpretar vacíos de funciones de pago | los vacíos de esas funciones no se interpretan |
| user agent | obligatorio | no | necesaria para comparar fuentes (I-14) | sin equivalencia entre fuentes |
| URLs de inicio | obligatorio | no | necesaria para `Crawl Depth` (ANALYSIS) | profundidad no interpretable |
| configuración de nofollow | obligatorio | no | necesaria para agregados (ANALYSIS) | agregados solo diagnósticos |
| nombre original del fichero | opcional | — | informativo | — (ya en `RawArtifact.original_name`) |
| notas del operador | opcional | — | informativo | — |
| idioma de la interfaz/export de SF (`ui_language`) | **no se declara** | — | derivado al identificar el esquema del export (§34.9); `TransformationStep.parameters` | — (un esquema no identificado → rechazo, §34.9) |
| separador decimal, formato de fecha | no se declaran | — | derivados del **esquema de export verificado**; observado en 19.8 EN/ES (§34.10), no generalizable | — |
| hash y fecha de ingesta | no se declaran | — | ya en `RawArtifact` | — |
| huella de cabeceras | no se declara | — | **calculada** desde el RAW (parámetro del paso) | — |

Resumen: **4 valores conocidos obligatorios** declarados (versión, tipo de export, zona horaria, rendering), más la
precondición de esquema identificado (§34.9); el resto de campos obligatorios admiten `unknown`; el catálogo completo
es §34.2.

### 24.3 Decisiones abiertas

- **OD-1:** **AUTHORIZED** (especificación V2, §34; ADR-038 A1). Implementación no autorizada.
- **OD-3:** ingesta de la configuración exportada de SF (V-c) como RawArtifact, que podría sustituir la declaración manual.

## 25. Known Gaps

| Id | Gap | Estado (R3) | Bloquea la primera integración |
|---|---|---|---|
| G1 | `import_metadata` | principios DECIDED (ADR-038); estructura AUTHORIZED (OD-1 V2, §34; ADR-038 A1); implementación no autorizada | no (especificación cerrada) |
| G2 | configuración desconocida | DECIDED (ADR-036 A2.1), no implementado | no (decidido) |
| G2b | mapeo no verificado ≠ ausencia | principio DECIDED (ADR-036 A2.2); representación DECIDED (ADR-039, `mapping_unverified`); no implementado | no (decidido) |
| G3 | cardinalidad con rendering | DECIDED para Text Only (ADR-036 A2.4); rendering futuro OD-5 | no |
| G4 | encabezados | DECIDED (PD-1, ADR-036 A2.3): `headings[]` es el concepto NORMALIZED; las columnas de SF quedan RAW y no se mapean | no |
| G5 | directivas y campos condicionales | APPROVED (PD-9): RAW hasta V-b/V-e/V-f/V5/V7 | no por clasificación; sí vía G2b |
| G6 | enlaces | exports de enlaces OPEN (D-1c) | no |
| G7 | datos estructurados | sin modelo | no |
| G8 | hreflang (canal sitemap) | sin modelo | no |
| G9 | deriva de versión | política de esta especificación (§21) | no |
| G10 | Size | APPROVED (PD-7): RAW; `body_size` = `not_supported` | no |
| G11 | HTML-first | HYPOTHESIS | no |
| G12 | celda de texto vacía | BLOCKED (V-n) | **sí**, para la ausencia de títulos, descripciones y canonical |
| G13 | `document_status` de filas no-2xx | BLOCKED (V1) | **sí** |
| G14 | `alt` de enlaces con imagen | gap de `Link` | no |
| G15 | estado de la Collection frente a completitud del crawl | DECIDED (ADR-038 A1, opción A): la completitud del crawl es Coverage Analysis futura; el registro del rechazo de un import, DECIDED (ADR-039, `NormalizationOutcome`) | no (decidido) |
| G16 | Coverage Analysis | capacidad futura de ANALYSIS (ADR-038), no implementada | no |

## 26. Open Questions

| Id | Pregunta | Depende de | Decide |
|---|---|---|---|
| OD-1 | Estructura de `import_metadata` | — | **AUTHORIZED** (especificación V2, §34; ADR-038 A1). Pendientes del catálogo, no de la estructura: V-b, V-c, V-k |
| OD-2 | `configuration_unknown` | — | **CERRADA** (ADR-036 A2.1) |
| OD-3 | Ingesta de la configuración exportada | V-c | usuario + `architecture-decision` |
| OD-4 | Encabezados de SF | — | **CERRADA** (PD-1, ADR-036 A2.3) |
| OD-5 | Diseño de `HtmlDocument` con rendering (principio en ADR-036 A2.4) | licencia de pago | futuro ADR de rendering (no bloquea) |
| OD-6 | Contenedor para enlaces sin documento (D-1c) | V11–V13 | usuario + `architecture-decision` (no bloquea) |
| OD-7 | Confirmación de la tabla completa de §12.2 y de ADR-036 D-1f (los cambios de columnas ya están aprobados en PD-1, PD-7, PD-8, PD-9) | — | usuario |
| OD-8 | `document_status` para filas no-2xx sin columnas de documento | V1 | usuario tras V1 — **BLOCKED** |
| OD-9 (acotado) | Fase y lugar donde se registra el rechazo de un import (esquema no identificado, `import_metadata` inválido) y estado terminal de la Collection | — | **CERRADA** (ADR-039: `NormalizationOutcome`, la Collection no cambia) |
| OD-10 | Nombre de la capability | 1B.4 | catálogo (no bloquea) |
| OD-11 | Poblar `discovery_depth` desde `Crawl Depth` en el futuro | V6, URLs de inicio, modo de crawl | `architecture-decision` (no bloquea: PD-8) |
| OD-12 | Representación del estado "mapeo no verificado" (principio en ADR-036 A2.2) | — | **CERRADA** (ADR-039: nivel `mapping_unverified`) |

## 27. Risks

| Riesgo | Efecto | Mitigación |
|---|---|---|
| Cobertura invisible (500 URLs) | hallazgos de ausencia falsos | `truncation` en `import_metadata`; completitud nunca inferida; Coverage Analysis futura (ADR-038 A1) |
| Vacíos falsos por configuración desconocida | "sin noindex" cuando no se extrajo | §19 |
| Interpretaciones importadas como hechos | "indexable" = "indexada" | §12, §13.1 regla 2 |
| Orden de encabezados inventado | análisis de estructura falso | PD-1 |
| Doble autoridad | datos de GSC/GA4 duplicados | §4, §32 |
| Deriva de versión | columnas mal mapeadas | §21 |
| Documentación 24.x aplicada a 19.8 | semántica incorrecta (Size) | §21 regla 1 |
| Datos de cliente en el repositorio | incumplimiento de confidencialidad | fixtures sintéticos; exports solo en `data/` git-ignorado |
| Implementación prematura | modelo contaminado | STATUS: BLOCKED |

## 28. Verification Plan

Método [R]: el usuario rastrea con **SF 19.8 gratuita** un **sitio de prueba controlado** y genera los exports;
el análisis usa agregados y fixtures sintéticos. Sin licencia de pago, credenciales ni servicios externos (V-g, V-h,
V-j requieren comprobar funciones de pago).

| Id | Qué verificar | Caso de prueba | Export | Desbloquea |
|---|---|---|---|---|
| V-a / V2 | Size y Transferred | con/sin compresión; con/sin `Content-Length`; chunked | Internal → All | PD-7 (semántica exacta) |
| V-b | valores por defecto de la extracción | noindex meta, `X-Robots-Tag`, meta refresh, paginación, amphtml, con configuración por defecto | Internal → All + configuración | PD-2, PD-9 |
| V-c | configuración exportable | guardar/exportar la configuración | fichero de configuración | OD-3 |
| V-d | `Status` | frase de estado no estándar | Internal → All | #3 |
| V-e / V8 | Meta Robots y bot | `robots` + `googlebot`; varias etiquetas | Internal → All (+ Directives) | #20 |
| V-f | formatos de Meta Refresh y X-Robots-Tag | cabecera con prefijo de bot; meta refresh con URL | Internal → All | #21, #22 |
| V1 | no-2xx con cuerpo HTML | 404 y 500 con HTML completo; 3xx con cuerpo | Internal → All | OD-8, §13.4 |
| V3 | sin respuesta | host que no responde / timeout | Internal → All, Response Codes | §13.4 |
| V4 | bloqueadas por robots | `Disallow` enlazado, con cada opción de robots | Internal → All | §13.4 |
| V5 / V6 | redirecciones y profundidad | 301, 302, cadena, meta refresh, JS redirect | Internal → All, Redirect Chains | #57, OD-11 |
| V7 | columnas adicionales | 2 títulos, 2 H1, 2 meta robots, 2 cabeceras X-Robots-Tag | Internal → All | regla de truncado; #6, #9, #21, #23 |
| V9 | URLs no ASCII | acentos y `%XX` | Internal → All | #0, #61 |
| V10 | recursos no HTML | imágenes, CSS, PDF | Internal → All | cobertura |
| V11–V13 | exports de enlaces | anclas, `nofollow`, imágenes enlazadas | All Inlinks / Outlinks | OD-6 |
| V14 | truncado por límite | sitio > 500 URLs | Internal → All | PD-6 |
| V15 / V-k | huella de configuración; Spider frente a List | mismo sitio, distintas configuraciones y modos | Internal → All | catálogo §34.2 |
| V-n | vacío frente a ausente | `<title></title>` frente a sin `<title>`; `<h1></h1>` | Internal → All | G12 |
| V-h | Page Source | Store HTML activado | All Page Source | G11 |
| V-g, V-j | licencia de datos estructurados/hreflang; errores JS | — | — | G7, G8, G3 |
| V-m | versión 24.x | solo si se adopta | Internal → All 24.x | G9 |

Donde no se pueda verificar, la evidencia afectada se queda en RAW o explícitamente no autoritativa.

## 29. Acceptance Criteria

### 29.1 Para pasar de BLOCKED a VERIFIED

1. ~~PD-1…PD-10 aprobados~~ — **cumplido** (Round 3).
2. ~~`configuration_unknown` decidido~~ — **cumplido** (ADR-036 A2.1).
3. ~~OD-1: estructura de `import_metadata`~~ — **cumplido** (V2 autorizada, §34; ADR-038 A1).
4. ~~OD-9 (acotado): registro del rechazo de un import y estado terminal de la Collection~~ — **cumplido** (ADR-039).
5. ~~OD-12: representación del estado "mapeo no verificado"~~ — **cumplido** (ADR-039).
6. OD-7: tabla §12.2 y ADR-036 D-1f confirmadas por el usuario. **Pendiente.**
7. V1 verificado y OD-8 decidido, o las filas no-2xx sin columnas de documento excluidas explícitamente. **Pendiente.**
8. V-n verificado, o la ausencia de `Title 1`, `Meta Description 1` y `Canonical Link Element 1` aceptada
   explícitamente como no autoritativa. **Pendiente.**
9. Sin contradicciones abiertas entre esta especificación, los ADR y `PROJECT_STATE.md`.

VERIFIED **no** autoriza la implementación: AUTHORIZED requiere una instrucción explícita del usuario (AGENTS.md §3).

### 29.2 Criterios de aceptación de una implementación futura

1. El normalizer rechaza un import sin los campos obligatorios de §24, con un valor conocido obligatorio en `unknown`,
   o con versión/tipo/idioma de la interfaz de SF/cabeceras no verificados, registrando un `NormalizationOutcome`
   `rejected` y sin emitir objetos de evidencia (ADR-039).
2. Ninguna columna distinta de las 9 NORMALIZED llega a un campo normalizado (test por columna).
3. Ningún campo recibe `observed_absence` sin configuración conocida.
4. Exports ES y EN del mismo crawl producen los mismos objetos normalizados.
5. Determinismo e idempotencia (ADR-036 I-12, ADR-037).
6. Provenance: Collection, RawArtifact CSV y localizador de fila; `run_id = None`.
7. La matriz de §13.4 se cumple con fixtures sintéticos por caso.
8. Equivalencia con el crawler nativo sobre un sitio sintético (ADR-036 I-14).
9. Fixtures sintéticos (`example.com`); el export real nunca entra en tests ni en el repositorio.
10. pytest, ruff (check y format), mypy e import-linter en verde, sin ampliar exclusiones.

## 30. Implementation Gate

```text
SPEC: SPEC-SF-001 — SF_INTEGRATION
STATUS: BLOCKED
IMPLEMENTATION: NOT AUTHORIZED (no Screaming Frog implementation of any kind is authorized)
CRITICAL PATH: PARKED — the Toolkit does not depend on this integration (2026-09-30)

Round 3: COMPLETED — PD-1…PD-10 APPROVED
Formalized: ADR-036 amendment A2 (PD-1 prefix rule, PD-2, PD-3), ADR-038 (PD-5, PD-6 principles);
            PD-1 mapping, PD-4, PD-7, PD-8, PD-9, PD-10 in this specification

Blocking items — architecture: NONE (all resolved)
  (B-1 OD-1 import_metadata structure: RESOLVED — specification AUTHORIZED, §34; ADR-038 A1)
  (B-2 OD-9 narrowed, import rejection record: RESOLVED — ADR-039, NormalizationOutcome; Collection unchanged)
  (B-3 OD-12 "mapping not verified": RESOLVED — ADR-039, Unavailability level mapping_unverified)

Blocking items — empirical verification (SF 19.8, controlled site):
  B-4  V1 / OD-8  non-2xx rows without document columns
  B-5  V-n        empty vs absent text cells

Blocking items — user confirmation:
  B-6  OD-7   full §12.2 table and ADR-036 D-1f

Decided in Round 3 (no longer blocking):
  headings (headings[] NORMALIZED; SF H1-1/H2-n RAW, not mapped), conditional fields (RAW until verified), Size (RAW), Crawl Depth (ANALYSIS),
  configuration_unknown (decided, not implemented), 0..1 HtmlDocument for text-only

Not blocking the first (Internal→All, text-only) integration:
  rendering (OD-5), link exports (OD-6), structured data, sitemap hreflang, HTML-first (H), capability name (OD-10),
  future discovery_depth mapping (OD-11)

Forbidden until AUTHORIZED:
  SF collector, SF normalizer, import_metadata implementation, rendering, HTML-first acquisition,
  new or modified canonical models, storage changes

Parked (out of the critical path):
  Reactivation requires B-4 and B-5 (controlled-site SF 19.8 exports, §28: V1 and V-n) and B-6 (OD-7), plus the
  PD-4 3xx reading confirmation (§31). Until then no Toolkit work may depend on Screaming Frog data.
  ADR-039 is generic (all sources); its implementation, when authorized, does not reactivate this integration.

Next step when reactivated (VERIFY):
  SF 19.8 verification exports on a controlled site (V1, V-n first; §28)
  → user confirmation of OD-7 and of the PD-4 3xx reading
  → re-evaluate §29.1 (BLOCKED → VERIFIED only when every item is met)
```

## 31. Round 3 — Approved Decisions

Round 3 completada: el usuario aprobó PD-1…PD-10. Donde la aprobación precisó la propuesta, prevalece la redacción
aprobada.

| Id | Decisión aprobada | Formalizada en | Parte BLOCKED |
|---|---|---|---|
| PD-1 (corregida) | H1–H6 son evidencia SEO relevante. **`HtmlDocument.headings[]` es NORMALIZED** y representa la estructura canónica H1–H6 del documento; sobre ella el Toolkit audita existencia, cantidad, orden y jerarquía cuando una fuente aporta información suficiente. `H1-1`, `H2-1`, `H2-2`… de SF quedan en RAW (no se descartan), **no** son entidades semánticas ni estructurales independientes y **no** se mapean a `headings[]`, porque Internal → All no garantiza la secuencia completa y ordenada. Sustituye a la redacción anterior "análisis derivado sobre RAW/ANALYSIS" | ADR-036 A2.3; esta especificación §12, §13.2, §16, §33.1 | — (la auditoría de encabezados es una capacidad futura de ANALYSIS sobre `headings[]`, no implementada) |
| PD-2 | `configuration_unknown` es un motivo de `not_available`, no una categoría nueva. Se distinguen `observed_absence`, `observed_empty`, `not_available`, `not_supported`, `feature_disabled`, `configuration_unknown`. "Tenemos el dato RAW pero su mapeo no está verificado" es un estado de verificación/mapeo, no de ausencia | ADR-036 A2.1, A2.2; §19 | — (representación del estado de mapeo decidida en ADR-039) |
| PD-3 | 0..1 `HtmlDocument` por recurso basta para Text Only; el modelo no cambia; en el futuro `raw_html` y `rendered_dom` se distinguirán y lo renderizado se vinculará a su ejecución/contexto; no se implementa rendering | ADR-036 A2.4; §22.3 | diseño del futuro ADR de rendering (OD-5, no bloquea) |
| PD-4 | HTTP response y representación son independientes; 404/500 con cuerpo HTML pueden dar documento; timeout, robots disallowed y fallo de transporte no dan documento; 301/302 no se convierten **automáticamente** en `HtmlDocument`; el non-2xx de SF sin columnas de documento queda pendiente de V1, sin inferencia | ADR-035 K-3, ADR-036 D-1j/I-4/I-6 (ya decididos); §13.4 | V1 / OD-8 |
| PD-5 | Contexto de importación explícito; campo obligatorio ≠ valor conocido obligatorio; un campo obligatorio puede ser `unknown`; nada necesario se omite en silencio; `unknown` ≠ `false`; nombre de fichero y notas son informativos; lista mínima de campos de §24 | ADR-038; §24; estructura: OD-1 V2 §34, ADR-038 A1 | — (OD-1 AUTHORIZED) |
| PD-6 | `Collection.status` describe la importación del artefacto, no la completitud del crawl; la cobertura del crawl es otra dimensión; no se infiere por número de filas; truncado desconocido = `unknown` solo en `import_metadata` (sin copia a `CoverageReport.known_gaps`, opción A); `CoverageReport` = cobertura de adquisición/ingesta; Coverage Analysis es una capacidad futura; "falta en SF" ≠ "SF debió rastrearla" | ADR-038; ADR-038 A1; §9 | — (registro del rechazo de un import decidido en ADR-039) |
| PD-7 | `Size` RAW; nunca `body_size`; `body_size` = `not_supported` para SF mientras no haya equivalencia demostrada | esta especificación §12, §33.3 | semántica exacta (V-a, no bloquea) |
| PD-8 | `Crawl Depth` ANALYSIS; propiedad del grafo y la configuración; no se mapea a `discovery_depth`; no recalculable desde Internal → All | esta especificación §12, §33.4 | — |
| PD-9 | X-Robots-Tag, Meta Refresh, Redirect URL, rel next/prev, HTTP rel next/prev y amphtml quedan RAW; un vacío no es ausencia semántica; pasan a NORMALIZED solo tras verificar semántica, condiciones de extracción y representación de la ausencia | esta especificación §12, §13.3, §33.2 | V-b, V-e, V-f, V5, V7 (no bloquean la clasificación) |
| PD-10 | La autoridad la fijan la pregunta de auditoría y la semántica de la evidencia, no la herramienta; quien reexpone datos de otra fuente no le quita autoridad; SF solo es autoridad sobre sus interpretaciones; Source ≠ Collection ≠ RawArtifact ≠ Collector | esta especificación §7, §32 (coherente con AGENTS.md §5, §10) | — |

**Lectura de PD-4 para 301/302 [I]:** "no automáticamente" significa que el código 3xx **por sí solo** no crea un
documento. El crawler nativo (ADR-036 D-1j, implementado) solo crea documento si hay cuerpo no vacío con media type
HTML declarado, lo que es coherente con esta lectura. Si la intención aprobada fuera excluir **siempre** los
documentos de respuestas 3xx, contradiría D-1j y requeriría una enmienda explícita: se registra para confirmación.

## 32. Cross-Source Authority (R3-B10)

Source ≠ Collection ≠ RawArtifact ≠ Collector: la autoridad es de la **fuente** (proveedor u origen del hecho); cada
adquisición es una Collection distinta; nunca se fusionan Collections de fuentes distintas.

| Concepto | Autoridad primaria | Otras fuentes que lo exponen | Papel de esas otras fuentes |
|---|---|---|---|
| Respuesta HTTP (estado, cabeceras) a un crawler | **el servidor**, observado por cada crawler en su Collection | native crawler, SF, JetOctopus (crawl) | observaciones independientes; comparación diagnóstica (I-14); una fuente declarada por pregunta |
| Documento HTML (títulos, canonical, directivas) | **el documento**, extraído por el crawler de la Collection | native crawler, SF, JetOctopus | idem |
| DOM renderizado | **la ejecución de render** que lo produjo | SF (pago) | — |
| Lo que Googlebot pidió y recibió | **logs del servidor** | JetOctopus (logs) | JetOctopus es el agregador de esos logs |
| Estado de indexación y canonical elegido por Google | **GSC** (URL Inspection / Page indexing) | SF (integración), JetOctopus (vía GSC) | agregadores: se adquiere de GSC |
| Clics, impresiones, CTR, posición media | **GSC** | SF (integración), JetOctopus (vía GSC) | agregadores |
| Sesiones, engagement, conversiones | **GA4** | SF (integración), JetOctopus (GA4, [VR]) | agregadores |
| CWV de usuarios reales | **CrUX** | PSI (bloque de campo), SF (vía PSI) | PSI y SF reexponen CrUX |
| Rendimiento de laboratorio | **Lighthouse / PSI** (su ejecución) | SF (vía PSI) | agregador |
| Posiciones en una SERP concreta | **DataForSEO** (observación de SERP en un contexto) | — | — |
| Volumen de búsqueda | **Google Ads vía DataForSEO** (estimación de terceros) | — | — |
| Menciones y evidencia externa | **el documento externo**, encontrado por Web Search | — | Web Search es el mecanismo de descubrimiento |
| Ficha de un negocio en Google | **Google Business Profile** | Uberall, DataForSEO Business Data | Uberall informa del estado que sincronizó; DataForSEO observa |
| Estado de sincronización multi-directorio | **Uberall** (lo que Uberall conoce) | — | la ficha publicada en cada directorio requiere observación independiente |
| Indexability, Link Score, legibilidad, near duplicates, validaciones de SF | **SF** (TOOL-SPECIFIC) | — | nunca hecho canónico |
| Profundidad, agregados de enlaces, indexabilidad propia | **el Toolkit** (ANALYSIS en un Run) | SF, JetOctopus (sus propios cálculos) | referencia diagnóstica |
| Elegibilidad de datos estructurados en Google | **Google** (Rich Results / URL Inspection) [VR acceso] | SF (validación propia) | TOOL-SPECIFIC |

Regla: SF no es autoridad por proveer un campo. Cuando SF reexpone datos de otro proveedor, se trata como agregador
(`PROVEEDOR → SF → EXPORT`) y el dato se adquiere del proveedor original.

## 33. Round 3 — Análisis de los bloqueos

### 33.1 R3-B1 — H1/H2

Evidencia:
- [O] el export solo tiene `H1-1`, `H2-1`, `H2-2`; no hay `H1-2` ni H3–H6 (los 3 ficheros).
- [O] `H2-2` nunca está lleno con `H2-1` vacío (0 filas); en 2 filas `H2-2` = `H2-1`: las columnas son **apariciones**
  (conservan duplicados), no valores únicos.
- [F] la pestaña h1 analiza "first h1" y tiene filtros "multiple" y "non-sequential" (resumen de la guía de pestañas):
  SF conoce más encabezados de los que exporta en estas columnas.
- [O] `models/crawl.py` + `web/html.py`: el `headings` canónico es la lista de **todos** los H1–H6, en **orden
  documental**, con el texto normalizado en espacios y **conservando los vacíos** (`Heading(level, "")`).
- ADR-036 I-14: una lista `source_truncated` se compara como **prefijo**.

Respuestas:
1. **Orden documental:** entre niveles, **no** se conserva (columnas agrupadas por nivel) [O]. Dentro de un nivel,
   "H2-1 antes que H2-2" es compatible con el orden documental, pero no está verificado [VR].
2. **Todos los encabezados:** no (sin H3–H6; como mucho 1 H1 y 2 H2 en este export) [O].
3. **Vacíos:** una celda vacía no distingue "sin H1", "H1 vacío" o "no extraído" [I] (V-n, configuración).
4. **Duplicados:** se conservan como apariciones [O].
5. **Más encabezados que columnas:** se pierden; si aparecen columnas adicionales (`H1-2`…) depende de los datos o de
   la configuración (SF-10, V7).
6. **Semántica:** no coincide. `[H1-1, H2-1, H2-2]` no es un prefijo de la lista documental (un H2 puede preceder al
   H1), y la normalización de texto de SF no está verificada frente a la nativa.

Decisión: **PD-1 (corregida; ADR-036 A2.3)**.
- **`HtmlDocument.headings[]` es NORMALIZED** y es la representación canónica de la estructura H1–H6 del documento:
  todos los encabezados, en orden documental, con nivel y texto (los vacíos incluidos).
- **Objetivo arquitectónico:** auditar la existencia, cantidad, orden y jerarquía de H1–H6 sobre `headings[]` cuando
  una fuente aporte información suficiente (secuencia completa y ordenada). Hoy la aporta el crawler nativo.
- **`H1-1`, `H2-1`, `H2-2`… de Internal → All permanecen RAW.** Son proyecciones parciales del export, **no** entidades
  semánticas ni estructurales independientes: no hay un concepto canónico "H1-1" ni "primer H1" separado de
  `headings[]`, y ninguna auditoría de encabezados se construye sobre ellas.
- **No se mapean a `headings[]`**: el export no garantiza la secuencia completa y ordenada (respuestas 1, 2, 5 y 6).
  Para este export, `headings` = `not_supported`.
- Incluso si V7 mostrara columnas adicionales (`H1-2`, `H3-1`…), seguiría sin haber orden entre niveles; solo una
  fuente que entregue la secuencia completa (p. ej. el HTML de "All Page Source", §23, tras verificarlo) podría
  alimentar `headings[]`.

### 33.2 R3-B2 — Campos condicionales

| Campo | Cuándo existe | Cuándo está vacío | No disponible | Función no activada | Autoridad | Categoría R3 | Ausencia |
|---|---|---|---|---|---|---|---|
| X-Robots-Tag 1 | cabecera presente y extracción activa [F: pestaña Directives] | sin cabecera **o** no extraída: indistinguible [O] | varias cabeceras → ¿columnas adicionales? (V7) | desconocido: defaults no documentados (V-b) | el servidor | RAW | `x_robots_tag` según OD-12 (ADR-039: `mapping_unverified`); tras verificar: vacío + configuración conocida = ausencia observada |
| Meta Refresh 1 | `<meta http-equiv=refresh>` presente y extraído [I] | indistinguible [O] | varias etiquetas (V7) | V-b | el documento | RAW | idem (`meta_refresh`) |
| Redirect URL | fila de redirección [I] | en no-redirecciones es estructural [I]; sin redirecciones en el dataset [O] | tipos no HTTP (HSTS, JS, meta refresh) [F] | — | el servidor (solo con `HTTP Redirect`) | RAW | `location` según OD-12 (ADR-039: `mapping_unverified`) hasta V5 |
| rel="next"/"prev" 1 | `<link rel=next/prev>` presente y extraído [F: pestaña Pagination] | indistinguible [O] | V7 | V-b | el documento | RAW | idem (`rel_next`, `rel_prev`) |
| HTTP rel="next"/"prev" 1 | cabecera `Link` con esos `rel` [I, solo por nombre] | indistinguible [O] | V7 | V-b | el servidor | RAW | idem (`link_header`) |
| amphtml Link Element | `<link rel=amphtml>` [I, solo por nombre] | indistinguible [O] | V7 | V-b | el documento | RAW | idem (`amphtml`) |

Ninguno tiene **un solo valor observado** en el dataset [O]; su lectura de vacío depende de una configuración no
documentada [F]. Decisión: **PD-9**. Un vacío no se convierte en "sin directiva", "sin redirección" ni "sin paginación".

### 33.3 R3-B7 — Size

- [F, 24.x] `Size` = tamaño tomado de `Content-Length`; 0 si falta. [F] `Transferred` = bytes realmente transferidos,
  que puede ser menor que `Size` si hay compresión.
- [O] `Size` > `Transferred` en las 192 filas HTML (razón 4,20–8,41; mediana 4,73); `Size` = `Transferred` = 0 en las
  filas JS y 404; `Size` estable y `Transferred` volátil entre dos crawls (SF-13).
- [I] Si `Size` fuera el `Content-Length` de una respuesta comprimida, coincidiría aproximadamente con `Transferred`;
  la observación sugiere un tamaño **descomprimido**, lo que contradice la propia definición. Con
  `Transfer-Encoding: chunked` no hay `Content-Length` y la definición daría 0; los valores observados no son 0. No hay
  cabeceras en el dataset para comprobarlo.
- [O] el canónico `HttpResponseFacts.body_size` del nativo = longitud del cuerpo **tal como se recibió** (tras el
  transfer decoding, **sin** content decoding: bytes comprimidos si hay `Content-Encoding`).
- Conclusión **VERIFIED (R3)**: con cualquiera de las dos lecturas plausibles, `Size` no equivale a `body_size`
  (descomprimido ≠ codificado; y 0 mezcla "sin cabecera" con "cero"). La semántica exacta sigue **[VR]** (V-a).
  `Transferred` tampoco se mapea: puede incluir cabeceras o sobrecarga del transporte [VR] y es volátil.
- Decisión: **PD-7**.

### 33.4 R3-B8 — Crawl Depth

- [F] clics desde la página inicial. [O] valores 0 (×1), 1 (×32), 2 (×161); no correlaciona con `Folder Depth`.
- Depende de [I][VR]: las URLs de inicio; el modo (Spider frente a List, V-k); qué enlaces se siguen (por defecto no
  `nofollow`/`sponsored`/`ugc` [F]); robots.txt (respetar o ignorar [F]); el tratamiento de redirecciones, canonicals y
  sitemaps (V6); el modo de rendering (enlaces JS); y los límites (profundidad, URLs).
- **Grafo frente a recurso:** el valor es enteramente una propiedad del grafo del crawl bajo una configuración; el
  recurso solo aporta la URL. No es un hecho del recurso.
- **Reproducibilidad:** solo con las mismas URLs de inicio, la misma configuración y el conjunto completo de enlaces;
  Internal → All no trae enlaces [O], así que el Toolkit no puede recalcularlo desde este export.
- **Relación con `discovery_depth`:** el modelo lo admite con `depth_semantics` (contexto de descubrimiento de la
  adquisición). Poblarlo desde SF exige V6 + URLs de inicio + modo de crawl conocidos (OD-11); hoy no.
- Decisión: **PD-8** (ANALYSIS confirmada; `discovery_depth` = `not_supported` para SF).

## 34. OD-1 V2 — Estructura de `import_metadata` (SPECIFICATION AUTHORIZED)

> **Estado: SPECIFICATION AUTHORIZED** (autorización documental del usuario). Formalizada en **ADR-038 enmienda A1**.
> Pasará a IMPLEMENTED/VALIDATED solo cuando se implemente y valide; **no** está FROZEN.
> **IMPLEMENTATION: NOT AUTHORIZED.**

### 34.1 Ubicación y capas

| Concepto | Qué contiene | Qué no contiene |
|---|---|---|
| `Source` (`screaming_frog`) | el proveedor persistente | nada de un import concreto |
| `Collection` | una importación concreta; `request` = solo la identidad del export (`export_type`); `import_metadata` = contexto que el RAW **no** contiene | lo derivable del RAW |
| `RawArtifact` | los bytes (CSV; en el futuro, el fichero de configuración, V-c) | contexto declarado |
| `TransformationStep.parameters` | lo **derivado** del RAW (§34.4) | declaraciones |
| datos normalizados (`unavailable`) | `not_available(configuration_unknown)`, `feature_disabled`… como **consecuencia** | estados de metadata |
| mapeo / adaptador | `mapping_unverified` (OD-12) | propiedades del dataset |

**Opción A (DECIDED, ADR-038 A1):**
- `Collection.status` describe la importación;
- `CoverageReport` representa **exclusivamente** la cobertura de adquisición/ingesta (ADR-035 K-4);
- `truncation` vive **solo** en `import_metadata` y **no** se copia a `CoverageReport.known_gaps`;
- `known_gaps` no expresa incertidumbre sobre la completitud del crawl;
- la completitud del crawl pertenece a la futura Coverage Analysis y no se infiere de `Collection.status`, del número
  de filas, de `truncation` ni del número de URLs importadas.

### 34.2 Modelo genérico frente a catálogo de la fuente

**Modelo genérico (`ImportMetadataEnvelope`), común a toda fuente `import_export`:**
- `catalog` (id + versión, p. ej. `screaming_frog.internal_all/1`), obligatorio;
- `declared_by` (alias o rol), obligatorio si alguna entrada tiene `basis = declared`;
- `notes`, opcional e informativo;
- `entries`: cada entrada en exactamente uno de `known` | `unknown` | `not_applicable`:
  - `value` y `basis` existen si y solo si `state = known`;
  - `basis` ∈ {`declared`, `artifact_verified`}; `artifact_verified` exige `evidence` (un RawArtifact de la misma
    Collection + método);
  - `not_applicable` exige `justification` (tipo de export u otra entrada `known`);
  - un grupo (p. ej. `extraction_config`) contiene sub-entradas con los mismos estados.
- `known` ≠ verificado: `declared` = lo afirma el operador, sin artefacto que lo establezca. Contrastar una declaración
  con el RAW es **validación** (si falla, rechazo), no cambia la base.
- `configuration_unknown` y `mapping_unverified` **no** son estados de una entrada.
- A nivel genérico **ningún campo de contenido es obligatorio**: lo decide el catálogo.

**Catálogo `screaming_frog.internal_all/1` (SF Internal → All V1):** los requisitos de abajo son de **este** catálogo,
no reglas globales. K = known, U = unknown, NA = not_applicable; D = declared, AV = artifact_verified.

| Campo | Obligatorio | Valor conocido obligatorio | Estados | Basis hoy | Configuración (U → `configuration_unknown` en datos dependientes) |
|---|---|---|---|---|---|
| `sf_version` | sí | **sí** | K | D (AV si V-c) | no |
| `export_type` (pestaña + filtro) | sí (también en `request`) | **sí** (`internal:all`) | K | D; validado contra la huella de cabeceras | no |
| `crawl_timezone` | sí | **sí** | K | D | no |
| `rendering_mode` | sí | **sí** (`text_only` en V1, ADR-036 A2.4) | K | D (AV si V-c) | no |
| `rendering_config` | sí | no | NA en V1 (por `rendering_mode = text_only`) | — | sí |
| `crawl_mode` | sí | no | K, U | D, AV | sí (solo ANALYSIS) |
| `start_urls` | sí | no | K, U; NA si y solo si `crawl_mode = list` (K) | D, AV | no |
| `url_list_ref` | sí | no | K, U; NA si y solo si `crawl_mode = spider` (K) | D, AV | no |
| `scope_config` | sí | no | K, U | D, AV | sí (cobertura) |
| `url_limit` | sí | no | K, U | D, AV | no |
| `depth_limit` | sí | no | K, U (NA en List solo si se verifica, V-k) | D, AV | no |
| `truncation` (sí/no + causa) | sí | no | K, U | D | no |
| `user_agent` | sí | no | K, U | D, AV | sí |
| `robots_config` | sí | no | K, U | D, AV | sí |
| `follow_config` | sí | no | K, U | D, AV | sí (solo ANALYSIS) |
| `extraction_config.<función>` | grupo obligatorio; claves [VR] (V-b) | no | por función: K (`enabled`/`disabled`), U | D, AV | **sí** |
| `custom_extraction_config` | sí | no | K, U; NA solo si se verifica que Internal → All no los incluye | D, AV | sí |
| `licence` | sí | no | K, U | D | no |
| `crawl_analysis_executed` | no | no | K, U | D | sí (solo TOOL-SPECIFIC) |
| `crawl_ref` | no (obligatorio en catálogos multi-export) | no | K, U | D | no |

Precondición del catálogo V1 (no es una entrada): el juego de cabeceras del RAW debe identificarse de forma fiable
como un **esquema de export verificado** (§34.9). Si no se puede, el import se rechaza según §34.9.

`crawl_period` **no** forma parte de este catálogo: `Crawl Timestamp` + `crawl_timezone` dan de forma determinista el
**intervalo observado** (mín. → máx.), que es un dato derivado (§34.4). Ese intervalo describe cuándo se observaron
las filas presentes en el artefacto; no es el inicio ni el fin del crawl ni una afirmación de completitud. Para exports
sin marca temporal por fila, lo decidirá su propio catálogo.

### 34.3 `ui_language` frente al idioma de la web o del documento

Son dimensiones distintas que solo comparten la palabra "language":

```text
COLLECTION / IMPORT (contexto de la herramienta)
└── Screaming Frog: sf_version · export_type · ui_language
                                                 → idioma de la interfaz/export de SF (formato del artefacto)

NORMALIZED DOCUMENT (hechos del documento)
└── HtmlDocument
    ├── idioma declarado por el documento → hoy `HtmlDocument.html_lang` (valor de <html lang>, ADR-036)
    └── contenido

ANALYSIS (futuro, no implementado)
└── idioma detectado mediante análisis lingüístico → observación/análisis separada del idioma declarado
```

**Definición de `ui_language`:** idioma de la interfaz/exportación de Screaming Frog con la que se produjo un export.
- Es contexto del proceso de importación.
- **No** representa el idioma de la web, del documento ni del contenido.
- **No** puede alimentar `HtmlDocument.html_lang` ni ningún otro hecho del documento.
- Se deriva del RAW como **atributo de la variante de esquema** identificada por su juego de cabeceras mediante el
  mapeo verificado (§34.9).
- Al ser derivado, **no** se declara como entrada de `import_metadata`; se registra en `TransformationStep.parameters`.
- Qué características del export varían con él solo se afirma para los esquemas verificados (§34.10).

**Definición de `HtmlDocument.html_lang`:** el valor del atributo `lang` del elemento `<html>` de una representación
HTML, y nada más.
- Es un hecho NORMALIZED del documento (ADR-036) y su única evidencia es el propio documento HTML.
- No se infiere de `ui_language`, `Content-Language`, `hreflang`, la URL, el dominio, la sección rastreada ni del idioma
  detectado.
- Para SF Internal → All V1 el export no lo aporta [O] → `not_supported`.

**Dimensiones (ninguna sustituye automáticamente a otra):**

```text
ui_language             = idioma de la interfaz/export de Screaming Frog (contexto del proceso de importación)
HtmlDocument.html_lang  = idioma declarado por el documento HTML (<html lang>)
Content-Language        = idioma declarado por HTTP/servidor (no modelado; gap no bloqueante)
detected_language       = idioma determinado por un análisis futuro
hreflang                = relación hacia una representación alternativa lingüística/geográfica
```

**Idioma de la web o del documento:**

| Concepto | Qué es | Capa | Dónde se representa | Evidencia |
|---|---|---|---|---|
| `ui_language` | idioma de la interfaz/export de SF | contexto de importación | `TransformationStep.parameters` del paso de normalización | juego de cabeceras del CSV, identificado como un esquema de export verificado (§34.9) [O en 19.8 EN/ES] |
| idioma declarado por el documento (`declared_language`) | lo que el documento declara en `<html lang>` | NORMALIZED | `HtmlDocument.html_lang` (existente; el nombre conceptual `declared_language` no implica renombrar el modelo) | el atributo `lang` del `<html>`, extraído de la representación HTML (hoy, crawler nativo). **Internal → All no lo trae [O] → `not_supported` para este export** |
| idioma declarado por la respuesta HTTP (`Content-Language`) | declaración del servidor | candidato a hecho NORMALIZED de la **capa HTTP** en una especificación futura | **no modelado**: gap **no bloqueante**; no forma parte de `HtmlDocument` ni de OD-1 / SF V1 | cabecera HTTP |
| idioma detectado (`detected_language`) | resultado de un análisis lingüístico del contenido | ANALYSIS (futuro) | no existe | el contenido del documento + un método declarado |
| `hreflang` | relación hacia una representación alternativa (lingüística o geográfica) de la página | NORMALIZED (`HtmlDocument.hreflang`) | existente | `<link rel=alternate hreflang>`; **no** es el idioma del propio documento |

**Inferencias prohibidas:**
- `ui_language` → idioma de la web, del documento o del contenido (en cualquier sentido);
- `ui_language` → `HtmlDocument.html_lang` o cualquier campo de `HtmlDocument`;
- idioma declarado (`html_lang`) ↔ idioma detectado: ninguno sustituye al otro;
- `Content-Language` ↔ `html_lang`: son declaraciones distintas (servidor frente a documento);
- `hreflang` (incluido el autorreferencial) → idioma declarado del documento;
- idioma de la sección rastreada, del dominio o de la URL (`/es/`) → idioma del documento;
- ausencia de `lang` → "sin idioma" o un idioma por defecto.

Ejemplos de independencia: interfaz de SF en español con `<html lang="en">`, e interfaz en inglés con
`<html lang="es">`. Ambos son válidos y no contradictorios.

### 34.4 Datos derivados del RAW (fuera de `import_metadata`)

| Dato | Se registra en |
|---|---|
| hash del fichero, momento de ingesta, content type, nombre original | `RawArtifact` (`raw_hash`, `acquired_at`, `content_type`, `original_name`) |
| encoding / BOM, delimitador, saltos de línea | `TransformationStep.parameters` |
| juego de cabeceras y su huella; columnas opcionales presentes | `TransformationStep.parameters` |
| esquema de export identificado (versión · export · variante de cabeceras) y el `ui_language` asociado a esa variante; el formato numérico solo cuando el esquema verificado lo documente (§34.10) | `TransformationStep.parameters` |
| número de filas | `TransformationStep.parameters`; `CoverageReport.obtained_units` de la **ingesta** |
| marca temporal por fila | `CrawlResource.observed_at` (con `crawl_timezone` declarada) |
| intervalo observado (mín./máx.) | `TransformationStep.parameters` o cálculo bajo demanda |

### 34.5 Invariantes

1. Contexto de importación solo en `Collection.import_metadata`; solo `export_type` va además en `request`.
2. Estados de entrada: `known` | `unknown` | `not_applicable`, exclusivos.
3. `known` ≠ verificado; la base (`declared` | `artifact_verified`) lo explicita; la validación contra el RAW no cambia
   la base.
4. `not_applicable` solo con justificación por el tipo de export u otra entrada `known`.
5. El modelo genérico no exige campos de contenido; los requisitos son de cada catálogo.
6. Todo campo obligatorio del catálogo está presente; omitido ≠ `unknown`.
7. Nada derivable del RAW se declara (§34.4).
8. Sin inferencia: `licence` no infiere `url_limit` ni `rendering_mode`; el número de filas no demuestra truncado;
   `unknown` ≠ `false`; la ausencia de una columna no implica `feature_disabled`.
9. Entrada de configuración en U → `not_available(configuration_unknown)` en los campos dependientes; `disabled` (K)
   → `feature_disabled`. Nunca en sentido inverso.
10. `truncation` solo en `import_metadata`, sin copia a `CoverageReport.known_gaps`; `CoverageReport` = cobertura de
    adquisición/ingesta; `Collection.status` = importación; la completitud del crawl nunca se infiere (ADR-038 A1).
11. Inmutable desde la creación de la Collection; una corrección = nueva Collection con los mismos bytes.
12. La provenance del paso registra una huella del sobre y la versión del catálogo.
13. Contexto de la herramienta ≠ hechos del documento ≠ análisis: `ui_language` nunca es evidencia del idioma de
    la web (§34.3).
14. `start_urls`, `url_list_ref` y `scope_config` son datos del cliente: solo en el store del proyecto.

### 34.6 Casos ambiguos

| Id | Caso | Tratamiento propuesto |
|---|---|---|
| A1 | declaración del operador | `known` + `basis = declared`; hoy todas las entradas `known` de SF V1 son `declared` |
| A2 | fichero de configuración de SF como fuente de `artifact_verified` | se ingiere en `acquiring`, pero las entradas se fijan en `requested`: **BLOCKED** (V-c + regla de inmutabilidad) |
| A4 | varios exports del mismo crawl | `crawl_ref` + comprobaciones de coherencia; obligatorio en catálogos multi-export |
| A5 | `licence = free` frente a `url_limit` | no se infiere; solo sirve para detectar incoherencias |
| A6 | `licence = free` + rendering JS | ¿aviso o rechazo? Depende de verificar la 19.8 |
| A7 | crawl detenido por el operador | causa `stopped_by_operator` en `truncation` |
| A8 | función inexistente en la 19.8 | NA solo si la documentación de esa versión lo prueba; si no, U |

### 34.7 Formalización

**ADR-038 enmienda A1** (aceptada; no implementada): ubicación (§34.1); sobre genérico + catálogo (§34.2); separación
declarado/derivado (§34.4); inmutabilidad; huella en la provenance; regla de consecuencia de configuración; separación
`ui_language` ≠ idioma del documento; identificación del esquema (§34.9); opción A (`CoverageReport` = cobertura de
adquisición/ingesta; sin copia del truncado).

### 34.8 Bloqueado (no impide la especificación de OD-1; sí la implementación)

- V-b (claves de `extraction_config`), V-c (configuración exportable; A2), V-k (modos de crawl; `depth_limit` en List),
  V14 (causas de truncado).
- Si Internal → All puede traer columnas de extracción personalizada.
- Identificador de crawl en la 19.8; coherencia licencia ↔ funciones (A6).
- Fuera de OD-1: V1, V-n. (OD-9 acotado y OD-12 quedaron decididos en ADR-039.)
- Gap no bloqueante: `Content-Language` no está modelado (futura especificación de la capa HTTP).

### 34.9 Identificación del esquema del export (AUTHORIZED)

Antes de interpretar ninguna columna, el juego de cabeceras del RAW se compara con los **esquemas de export
verificados** del catálogo (combinación versión de SF · tipo de export · variante de cabeceras). El import de ese export
**se rechaza** si:

1. no corresponde a ningún esquema verificado;
2. corresponde a más de uno con semántica distinta;
3. faltan columnas que el esquema exige;
4. hay columnas que el esquema no reconoce;
5. el esquema identificado contradice la versión de SF o el tipo de export declarados en `import_metadata`.

**Motivo:** sin un esquema verificado **no puede garantizarse la interpretación semántica de sus columnas**. No se
describe como un problema de "idioma desconocido". Lo que se rechaza es la **interpretación** (ADR-039): el rechazo
no produce ningún objeto de evidencia; se registra en un `NormalizationOutcome` con `outcome = rejected` y códigos
de motivo, y la Collection y su RAW no cambian (si el fichero se ingirió, la Collection queda `complete`).

Esquemas verificados hoy: **SF 19.8 · Internal → All · variante EN** y **SF 19.8 · Internal → All · variante ES**.

### 34.10 Evidencia de SF 19.8: verificado frente a no generalizable (AUTHORIZED)

**Observado solo en los 3 exports 19.8 analizados para V1** (Internal → All, licencia gratuita, 1 EN + 2 ES, misma
máquina y mismo SO):
- 63 columnas en el mismo orden en EN y ES; los nombres de las cabeceras cambian con la variante de interfaz [O];
- UTF-8 con BOM y CRLF en los tres [O];
- separador decimal: coma en los ES y punto en el EN, en `Response Time`, `Average Words Per Sentence`,
  `Flesch Reading Ease Score`, `Text Ratio` y `% of Total` [O];
- valores traducidos: `Indexability` (`No indexable` ↔ `Non-Indexable`), `Indexability Status`
  (`Error de cliente` ↔ `Client Error`) y `Readability` (6 bandas; `Very Hard`/`Muy difícil` no aparece) [O];
- `Status` en inglés en ambas; `HTTP Version` `1.1`; `Crawl Timestamp` con el mismo formato [O];
- tras normalizar el separador, valores calculados idénticos entre EN y ES (194/194 en 4 columnas no volátiles) [O].

**No generalizable** (no se asume sin nueva verificación):
- a SF 24.x ni a otras versiones;
- a otros tipos de export;
- a otros idiomas de interfaz;
- a otras máquinas, entornos o locales del sistema; en particular, no está verificado que el separador decimal dependa
  en general del idioma de la interfaz y no de otros factores;
- que cada juego de cabeceras identifique de forma única versión y variante, especialmente entre versiones;
- que no se traduzcan otras columnas o valores ausentes del dataset.
