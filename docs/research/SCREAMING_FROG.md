# Screaming Frog SEO Spider — dossier de evidencia

> **Tipo:** evidencia de investigación (no es una decisión ni una especificación).
> **Especificación que lo usa:** [`docs/specifications/SF_INTEGRATION.md`](../specifications/SF_INTEGRATION.md) (STATUS: BLOCKED).
> **Origen:** análisis 1B.3b, SF Capability & Architecture Review Round 1 y Round 2 (septiembre de 2026),
> re-verificación agregada del dataset al persistir este documento.
> **Confidencialidad:** el dataset real está en `data/sf_sample/` (git-ignorado) y nunca entra en el repositorio,
> los tests ni la documentación. Aquí solo aparecen agregados; dominio, URLs y textos del sitio están redactados.

Etiquetas (AGENTS.md §15):

| Etiqueta | Significado en este documento |
|---|---|
| **[F]** | documentación oficial de Screaming Frog consultada en septiembre de 2026, que describe la versión **actual (24.x)**, no necesariamente la 19.8 |
| **[O]** | observado en el export real 19.8 (agregados) |
| **[D]** | declarado por el usuario, no contenido en el export |
| **[I]** | inferencia |
| **[H]** | hipótesis |
| **[VR]** | requiere verificación |
| **[R]** | recomendación |

Advertencia de método: las páginas de SF se leyeron a través de un resumidor. En una ocasión afirmó que ciertas
extracciones estaban "desactivadas por defecto" y una consulta literal lo desmintió; esa afirmación se descartó.
Solo se marca [F] lo que salió de consultas literales o concretas.

---

## 1. Versiones

| Hecho | Valor | Etiqueta |
|---|---|---|
| Versión del dataset | **19.8, licencia gratuita** | [D] (el export no contiene la versión: [O]) |
| Versión actual documentada | **24.3** | [F] página de producto |
| Distancia | 5 versiones mayores (20, 21, 22, 23, 24) | [F] |
| Límite de la versión gratuita | 500 URLs por crawl | [F] (24.x); para 19.8 [VR] |

Historial de versiones mayores [F] (página *release history*), solo lo relevante para la evidencia:

| Versión | Fecha | Novedades relevantes |
|---|---|---|
| 19.0 | 2023-07 | configuración unificada, segmentos, extracción personalizada visual |
| 20.0 | 2024-05 | Custom JavaScript Snippets, N-grams, Mobile Usability |
| 21.0 | 2024-11 | integraciones directas con APIs de IA, pestaña Accessibility |
| 22.0 | 2025-06 | similitud semántica, búsqueda semántica, "APIs mode", configurador avanzado de columnas |
| 23.0 | 2025-10 | reglas de embeddings de similitud semántica; PSI/Lighthouse migrado a "Insight Audits"; retención de crawls |
| 24.0 | 2026-05 | comparación automática de crawls, MCP del SEO Spider |

[I] Nada de lo añadido entre la 20 y la 24 (IA, similitud semántica, Accessibility, Custom JS, MCP) existe en la 19.8.
[I] El "configurador avanzado de columnas" (22.0) sugiere que el juego de columnas de un export puede depender de
la configuración en versiones recientes; para la 19.8 ver SF-10.

## 2. Documentación consultada

Consultada en septiembre de 2026:

- `https://www.screamingfrog.co.uk/seo-spider/` — versión actual, funciones gratuitas frente a licencia.
- `https://www.screamingfrog.co.uk/seo-spider/user-guide/tabs/` — definición de columnas.
- `https://www.screamingfrog.co.uk/seo-spider/user-guide/general/` — exports, CLI, scheduling, almacenamiento.
- `https://www.screamingfrog.co.uk/seo-spider/user-guide/configuration/` — extracción, rendering, límites, robots,
  custom extraction, link positions.
- `https://www.screamingfrog.co.uk/seo-spider/tutorials/crawl-javascript-seo/` — rendering.
- `https://www.screamingfrog.co.uk/seo-spider/tutorials/structured-data-testing-validation/` — datos estructurados.
- `https://www.screamingfrog.co.uk/seo-spider/tutorials/how-to-audit-hreflang/` — hreflang.
- `https://www.screamingfrog.co.uk/seo-spider/release-history/` — historial de versiones.

## 3. Dataset real

| Propiedad | Valor | Etiqueta |
|---|---|---|
| Ficheros | `internal_all_ui-en.csv..csv` (interfaz EN, 194 filas); `sampleenen.csv` (194) y `sampleenes.csv` (197), **ambos en interfaz ES** pese al nombre | [O] |
| Tipo de export | Internal → All | [D] (el export no lo declara: [O]) |
| Relación entre ficheros | el EN y `sampleenen.csv` cubren las mismas 194 URLs; `sampleenes.csv` es otra sección de idioma del mismo sitio | [O] |
| Codificación | UTF-8 con BOM; separador `,`; comillas `"`; fin de línea CRLF | [O] (3 ficheros) |
| Columnas | 63 en los 3 ficheros; cabeceras ES idénticas entre sí; ES↔EN mismo orden (mapeo posicional 63/63) | [O] |
| Filas descuadradas | 0 | [O] |
| Estados HTTP (EN) | 193 × `200`, 1 × `404`. Sin 3xx, 5xx, filas sin respuesta ni bloqueadas por robots | [O] |
| Tipos de contenido (EN) | 192 `text/html; charset=utf-8`, 1 `text/html` (el 404), 1 `application/javascript` | [O] |
| `HTTP Version` | `1.1` en las 194 filas | [O] |
| Hosts y esquemas | un solo host, todo `https`; 0 URLs no ASCII; 3 con query | [O] |
| Ventana del crawl | `Crawl Timestamp` de 19:08:55 a 19:09:19 del mismo día (24 s), formato `YYYY-MM-DD HH:MM:SS` **sin zona horaria** | [O] |
| Columnas 100 % vacías (EN) | **17**: `Meta Keywords 1`, `Meta Robots 1`, `X-Robots-Tag 1`, `Meta Refresh 1`, `rel="next" 1`, `rel="prev" 1`, `HTTP rel="next" 1`, `HTTP rel="prev" 1`, `amphtml Link Element`, `Link Score`, `Closest Similarity Match`, `No. Near Duplicates`, `Spelling Errors`, `Grammar Errors`, `Redirect URL`, `Redirect Type`, `Cookies` | [O] |
| Filas especiales | la fila `application/javascript` (200) y la del 404 tienen `Size`=0, `Transferred`=0, sin título, H1, hash, canonical ni `Last Modified`; la fila JS sale `Indexable` con `Word Count`=0 | [O] |

**Corrección registrada:** el análisis 1B.3b decía "12 columnas 100 % vacías"; su propia tabla y la re-verificación
dan **17**. La cifra correcta es 17.

El export **no se describe a sí mismo** [O]: no contiene versión de SF, licencia, tipo de export, idioma de la
interfaz, zona horaria, modo de crawl, modo de rendering, límites ni configuración de extracción.

Hallazgos previos del Phase 1A que siguen vigentes (detalle en `SOURCE_INVENTORY.md` A.5.1, SF-1…SF-14):
- SF-2: en los 3 exports 19.8 analizados (misma máquina y mismo SO), los exports con interfaz ES usan coma decimal y
  el EN punto [O]. **No está verificado** que dependa en general del idioma de la interfaz y no de otros factores, ni
  que ocurra en otras versiones, exports, idiomas, máquinas o locales;
- SF-5: `Hash` en hexadecimal sin ceros a la izquierda (longitudes 32 ×179, 31 ×12, 30 ×1) [O];
- SF-6: valores traducidos en `Indexability`, `Indexability Status` y `Readability`; `Status` en inglés en ambas interfaces [O];
- SF-10: el juego de columnas depende de los datos o de la configuración (`H2-2` existe, `H1-2` no) [O];
- SF-13: columnas volátiles entre dos crawls de la misma sección (`Response Time`, `Transferred`, `Hash`, `Crawl Timestamp`) [O].

## 4. Inventario de las 63 columnas (observación)

Rellenas = filas no vacías de 194 (export EN). "Derivable" se verificó numéricamente [O].

| # | Columna (EN) | Rellenas | Forma del valor | Relación verificada |
|---|---|---|---|---|
| 0 | Address | 194 | URL absoluta | igual a `URL Encoded Address` 194/194 |
| 1 | Content Type | 194 | media type + charset | — |
| 2 | Status Code | 194 | entero | — |
| 3 | Status | 194 | frase HTTP en inglés | coincide con el código en las 194 filas |
| 4 | Indexability | 194 | `Indexable` / `Non-Indexable` | JS 200 → `Indexable` |
| 5 | Indexability Status | 1 | `Client Error` | solo en el 404 |
| 6 | Title 1 | 192 | texto | — |
| 7 | Title 1 Length | 194 | entero | = `len(Title 1)` 194/194 |
| 8 | Title 1 Pixel Width | 194 | entero | modelo tipográfico de SF |
| 9 | Meta Description 1 | 182 | texto | — |
| 10 | Meta Description 1 Length | 194 | entero | = `len()` 194/194 |
| 11 | Meta Description 1 Pixel Width | 194 | entero | modelo tipográfico de SF |
| 12 | Meta Keywords 1 | 0 | — | — |
| 13 | Meta Keywords 1 Length | 194 | `0` | = `len()` 194/194 |
| 14 | H1-1 | 192 | texto | — |
| 15 | H1-1 Length | 194 | entero | = `len()` 194/194 |
| 16 | H2-1 | 188 | texto | — |
| 17 | H2-1 Length | 194 | entero | = `len()` 194/194 |
| 18 | H2-2 | 170 | texto | — |
| 19 | H2-2 Length | 194 | entero | = `len()` 194/194 |
| 20 | Meta Robots 1 | 0 | — | — |
| 21 | X-Robots-Tag 1 | 0 | — | — |
| 22 | Meta Refresh 1 | 0 | — | — |
| 23 | Canonical Link Element 1 | 192 | URL absoluta | autorreferencial (cadena exacta) 192/192 |
| 24–27 | rel="next"/"prev" 1, HTTP rel="next"/"prev" 1 | 0 | — | — |
| 28 | amphtml Link Element | 0 | — | — |
| 29 | Size (bytes) | 194 | entero | > `Transferred` en 192 filas; razón Size/Transferred 4,20–8,41 (mediana 4,73, media 4,83); 0 en las filas JS y 404 |
| 30 | Transferred (bytes) | 194 | entero | volátil entre crawls (SF-13) |
| 31 | Word Count | 194 | entero | 0 en la fila JS |
| 32 | Sentence Count | 192 | entero | — |
| 33 | Average Words Per Sentence | 192 | decimal | = Word Count / Sentence Count 192/192 |
| 34 | Flesch Reading Ease Score | 192 | decimal | — |
| 35 | Readability | 192 | banda traducida | bandas coherentes con Flesch (p. ej. `Normal` 60,1–68,1; `Fairly Hard` 50,4–60,0) |
| 36 | Text Ratio | 194 | decimal (0–25,7) | — |
| 37 | Crawl Depth | 194 | 0 ×1, 1 ×32, 2 ×161 | no coincide con `Folder Depth` |
| 38 | Folder Depth | 194 | entero | = carpetas del path 194/194 |
| 39 | Link Score | 0 | — | requiere Crawl Analysis [F] |
| 40 | Inlinks | 194 | entero | ≥ `Unique Inlinks` 194/194 |
| 41 | Unique Inlinks | 194 | entero | — |
| 42 | Unique JS Inlinks | 194 | `0` en todas | — |
| 43 | % of Total | 194 | decimal | = 100 · Unique Inlinks / 192 (páginas HTML 200) 194/194 |
| 44 | Outlinks | 194 | entero | ≥ `Unique Outlinks` 194/194 |
| 45 | Unique Outlinks | 194 | entero | — |
| 46 | Unique JS Outlinks | 194 | `0` en todas | — |
| 47 | External Outlinks | 194 | entero | ≥ `Unique External Outlinks` 194/194 |
| 48 | Unique External Outlinks | 194 | entero | — |
| 49 | Unique External JS Outlinks | 194 | `0` en todas | — |
| 50–53 | Closest Similarity Match, No. Near Duplicates, Spelling Errors, Grammar Errors | 0 | — | funciones no activas o no ejecutadas |
| 54 | Hash | 192 | hex sin ceros iniciales | sin repeticiones en el fichero |
| 55 | Response Time | 194 | decimal (0,029–0,273) | volátil |
| 56 | Last Modified | 192 | fecha HTTP (`GMT`) | vacía en las filas JS y 404 |
| 57 | Redirect URL | 0 | — | no hay redirecciones en el dataset |
| 58 | Redirect Type | 0 | — | idem |
| 59 | Cookies | 0 | — | — |
| 60 | HTTP Version | 194 | `1.1` | — |
| 61 | URL Encoded Address | 194 | URL | = `Address` 194/194 (sin casos no ASCII) |
| 62 | Crawl Timestamp | 194 | fecha y hora locales sin zona | — |

Duplicados de texto [O]: `Title 1` repite 3 valores en 6 filas; `Meta Description 1`, 3 valores en 6 filas;
`H1-1`, 2 valores en 12 filas.

## 5. Definiciones documentadas de columnas [F, 24.x]

Paráfrasis de la guía de pestañas (no se asume que valgan igual para la 19.8):

| Columna | Definición documentada | Conflicto con [O] |
|---|---|---|
| Size | tamaño del recurso tomado de la cabecera `Content-Length`; 0 si la cabecera no viene | **sí**: con una respuesta comprimida, `Content-Length` sería el tamaño comprimido y coincidiría con `Transferred`; en el dataset Size es 4–8 veces mayor [I]. Además 0 mezcla "cabecera ausente" y "tamaño cero" |
| Transferred | bytes realmente transferidos; puede ser menor que Size si hay compresión | coherente con [O] |
| Response Time | segundos para descargar la URL | — |
| Hash | valor MD5 de la página; solo para duplicados exactos | el formato observado es compatible con MD5 hex sin ceros iniciales [O]. La Round 1 lo había marcado [VR] por no haberlo encontrado; la Round 2 encontró la definición |
| Text Ratio | caracteres de texto dentro de `<body>` / caracteres del HTML, en porcentaje | — |
| Link Score | métrica 0–100 de valor relativo por enlaces internos, similar a PageRank | propietaria |
| Crawl Depth | clics desde la página inicial | depende de las URLs iniciales y de la configuración [I] |
| Folder Depth | número de subcarpetas del path | verificado 194/194 |
| Indexability / Indexability Status | veredicto de SF y motivo | interpretación de SF |
| Word Count | "palabras" dentro de `<body>` sin marcado | tokenización no especificada [VR] |
| Readability | banda derivada de Flesch | verificado |
| Inlinks / Unique Inlinks / % of Total | recuentos del grafo de SF; % sobre páginas HTML 200 internas | verificado |
| Meta Robots 1 / X-Robots-Tag 1 | directivas encontradas en la URL / en la cabecera | la definición no indica a qué bot se aplica |
| Redirect Type | uno de: HTTP Redirect, HSTS Policy, JavaScript Redirect, MetaRefresh Redirect | solo "HTTP Redirect" es una respuesta del servidor [I] |
| Closest Similarity Match / No. Near Duplicates | similitud minhash; umbral por defecto 90 % | — |
| Last-Modified | vacía si el servidor no la envía | — |

## 6. Capacidades de SF

| Capacidad | Doc | Dataset | Licencia [F, 24.x] | Dependencia de configuración | Autoridad |
|---|---|---|---|---|---|
| Crawl HTTP (estados, redirecciones, cabeceras) | [F] | [O] estados, `Last-Modified`, `HTTP Version` | ambas | cabeceras completas: "HTTP Headers" (valor por defecto [VR]) | el sitio, observado por SF |
| On-page (title, meta, H1, H2) | [F] | [O] | ambas | Page Details | el sitio |
| Directivas (meta robots, X-Robots-Tag) | [F] | [O] vacías al 100 % | ambas | valor por defecto [VR] | el sitio |
| Canonicals (HTML + HTTP) | [F] | [O] HTML | ambas | — | el sitio |
| Hreflang (HTML, HTTP, sitemap) | [F] | [VR] | contradictorio [VR] | Store/Crawl Hreflang; Crawl Linked XML Sitemaps | el sitio |
| Sitemaps | [F] | [VR] | ambas | crawl de sitemaps; huérfanas = Crawl Analysis | el sitio |
| Grafo de enlaces (inlinks, outlinks, anchors, posición) | [F] | [O] solo agregados | ambas | posiciones configurables | el sitio + heurística de SF |
| Rendering JavaScript / DOM renderizado | [F] | [VR] | **pago** | modo JavaScript; timeout AJAX 5 s; ventana Googlebot Smartphone | el sitio renderizado por el Chrome de SF |
| Datos estructurados + validación | [F] | [VR] | contradictorio [VR] | JSON-LD / Microdata / RDFa | extracción: el sitio; validación: SF |
| Custom extraction / custom search | [F] | — | extraction: **pago** | reglas del usuario (XPath, CSS Path, Regex; contains / does not contain) | definida por el usuario |
| Duplicados exactos / near duplicates | [F] | [O] hash; near vacío | exact: ambas; near: **pago** | Crawl Analysis | SF (algoritmo) |
| Contenido (word count, legibilidad, ortografía) | [F] | [O] | ortografía: **pago** | — | SF (algoritmo) |
| Integraciones GSC / GA4 / PSI / link metrics | [F] | — | **pago** | API keys | **GSC, GA4, PSI, Majestic/Ahrefs/Moz** (SF agrega) |
| Page Source / Page Text ("All Page Source") | [F] | [VR] | Store HTML: [VR]; rendered: pago | "Store HTML" / "Store Rendered HTML" | el sitio |
| Issues / AI / visualizaciones / Looker Studio | [F] | — | varía | — | SF o modelos de IA |
| Guardar y abrir crawls, Crawl Comparison | [F] | — | pago | — | — |
| Scheduling / CLI | [F] | — | **contradictorio** (producto: gratis; guía general: requiere licencia); CLI: licencia | — | — |

Otros hechos de configuración [F, 24.x]:
- modo por defecto **Text Only** (HTML crudo); modo **JavaScript** con Chrome headless; existe un modo heredado "Old AJAX Crawling Scheme";
- robots.txt se respeta por defecto; opciones "Ignore robots.txt" e "Ignore robots.txt but report status";
- por defecto no sigue enlaces `nofollow`, `sponsored` ni `ugc` (configurable);
- "Limit Crawl Depth" se mide en enlaces desde el punto de inicio;
- "Link Positions": clasificación por subcadenas semánticas del XPath del enlace, configurable;
- un render lento puede omitirse y sus elementos no verse;
- licencia de pago: hasta ~5 M URLs según memoria y almacenamiento;
- **los valores por defecto de la extracción no están documentados** (directivas, cabeceras, tiempos, Store HTML) [VR].

## 7. Exports de SF

| Export | Evidencia | ¿Primaria? | ¿La cubre el crawler nativo? | Notas |
|---|---|---|---|---|
| Internal → All | núcleo por URL | mixta | parcial (sitios pequeños) | único export verificado |
| Page Titles / Meta Description / H1 / H2 | subconjuntos de Internal | redundante | — | — |
| Response Codes / External | estados internos y externos | sí | internos sí | — |
| Redirect Chains | cadenas | derivable | un salto por intercambio | — |
| Canonicals / Directives (bulk) | incluye canonical HTTP | sí | sí (cabeceras) | — |
| All Inlinks / All Outlinks / All Anchor Text | enlaces individuales + posición | **sí** | sitios pequeños | formato 19.8 [VR] |
| Hreflang | HTML, HTTP, sitemap | sí | solo HTML y cabecera | — |
| Sitemaps | URLs declaradas | sí | se adquieren (sin normalizer) | — |
| Structured Data (+ Validation Errors & Warnings) | marcado + validación | extracción sí; validación no | no | — |
| Images | alt, tamaño | sí | no | — |
| JavaScript (pago) | diferencias HTML original/renderizado | derivada | no | — |
| All Page Source / Page Text | cuerpo HTML | **sí** | el nativo guarda su propio cuerpo | formato [VR] |
| All HTTP Response Headers | cabeceras completas | sí | sí (sobre) | disponibilidad en 19.8 [VR] |
| Custom Search / Extraction | reglas del usuario | sí | no | — |
| Issues / AI / Accessibility / Screenshots / Archived website / PDFs | salidas de SF o de IA | no | — | — |
| Columnas de GSC / GA4 / PSI / link metrics | datos de terceros | no | — | agregador |

## 8. Temas específicos

- **Rendering [F]:** solo con licencia; con rendering activo, las columnas de Internal describen el DOM renderizado.
  Existen "Pages with Blocked Resources" y el export "Screenshots". Informes de errores JavaScript en la 19.8: [VR].
- **Page Source [F/VR]:** "All Page Source" existe; formato, separación original/renderizado y licencia para el HTML
  original: [VR].
- **Enlaces [F]:** posición por heurística configurable sobre el XPath; ruta del enlace (XPath) en formato de SF [VR];
  un "Link Origin" (enlace solo en el HTML renderizado) en la 19.8: [VR].
- **Datos estructurados [F]:** extrae JSON-LD, Microdata y RDFa si se activa; valida contra Schema.org y contra
  las funciones de resultados enriquecidos de Google; la propia documentación advierte que su validación no es
  perfecta y puede diferir del Rich Results Test. Internal → All no los incluye [O].
- **Hreflang [F]:** tres canales (`<link>` HTML, cabecera HTTP, sitemap XML); requiere configuración; "Unlinked"
  requiere Crawl Analysis; las validaciones (retorno, códigos, x-default, autorreferencia) son de SF.
- **Custom extraction [F]:** licencia de pago; semántica definida por el usuario.
- **Duplicados [F]:** exactos por hash (MD5); near duplicates por minhash con umbral del 90 % (licencia de pago).
- **Contradicciones de la documentación [F]:** datos estructurados y hreflang figuran como gratuitos en la página de
  producto y como "paid licence" en los tutoriales; scheduling figura como gratuito en la página de producto y como
  "requires a licence" en la guía general.

## 9. Interpretaciones propias de SF (TOOL-SPECIFIC)

Indexability, Indexability Status, Link Score, anchos en píxeles, Word Count, Sentence Count, Flesch, Text Ratio,
Hash (como señal de duplicado), Closest Similarity Match, No. Near Duplicates, Spelling/Grammar Errors, Redirect Type,
clasificación de posición de enlaces, validación de datos estructurados y de hreflang, "Issues" y salidas de IA.

[F] "Indexable" es el veredicto de SF. [O] la fila `application/javascript` con 200 sale `Indexable`, lo que
confirma que no es el estado de indexación en Google (autoridad: GSC / URL Inspection).

## 10. Relación con otras fuentes

SF desempeña cuatro papeles distintos [I]:
1. **observador** del sitio (estados, cabeceras, HTML): comparte el papel con el crawler nativo; cada crawl es una Collection distinta y nunca se fusionan (ADR-036 I-11);
2. **extractor** de elementos del documento (títulos, encabezados, canonical, directivas);
3. **intérprete** (TOOL-SPECIFIC, §9);
4. **agregador** de terceros (GSC, GA4, PSI, Majestic, Ahrefs, Moz): cadena `PROVEEDOR → SF → EXPORT`; esos datos se adquieren de la fuente original (`SOURCE_INVENTORY.md` A.5).

| Concepto | Autoridad | Papel de SF |
|---|---|---|
| Clics, impresiones, CTR, posición | GSC | ninguno (agregador) |
| Estado de indexación en Google | GSC (URL Inspection / Page indexing) | ninguno; su Indexability es interpretación propia |
| Respuesta HTTP a un crawler | el servidor, observado por un crawler | observador |
| DOM renderizado | ejecución de render | único productor disponible (licencia de pago) |
| Datos estructurados: presencia / validación / elegibilidad | documento / SF / Google | extractor / intérprete / ninguno |
| CWV de usuarios reales | CrUX | ninguno |
| Laboratorio | PSI / Lighthouse | ninguno (agregador) |
| Analítica | GA4 | ninguno (agregador) |
| SERP y mercado | DataForSEO | ninguno |
| Backlinks | fuera de alcance | ninguno (agregador) |

## 11. Limitaciones

- Cobertura invisible: un crawl gratuito se corta en 500 URLs sin que el export lo indique [F][O].
- Dependencia de la configuración: sin ella, una celda vacía no distingue "ausente" de "no extraído" [F: defaults no documentados].
- Una celda vacía de texto (`Title 1`, `Meta Description 1`, `H1-1`) no distingue "elemento ausente" de "elemento presente y vacío" [I][VR].
- Listas truncadas por columnas (`Title 1`, `H2-1`, `H2-2`…): solo primeras apariciones; sin H3–H6; orden documental desconocido.
- Deriva de versión: 19.8 frente a 24.x.
- Volatilidad: `Response Time`, `Transferred`, `Hash` y `Crawl Timestamp` cambian entre crawls.
- Coste y lentitud del rendering [F].

## 12. Verificaciones

### 12.1 Verificado

| Hecho | Base |
|---|---|
| Estructura del export 19.8 Internal → All (63 columnas, BOM, CRLF, cabeceras ES/EN) | [O] |
| Mapeo de cabeceras ES↔EN posicional 63/63 | [O] |
| Columnas derivables: longitudes, Average Words/Sentence, Readability, Folder Depth, % of Total | [O] |
| Canonical autorreferencial 192/192 | [O] |
| JS 200 → `Indexable` | [O] |
| Size > Transferred en 192 filas | [O] |
| Definiciones de columnas en la 24.x (§5) | [F] |

### 12.2 Pendiente

Las listas V1–V15 (cierre de D-1) y V-a…V-l (Round 2) se solapan. Correspondencia:

| Id | Pregunta | Equivale a |
|---|---|---|
| V1 | Filas 3xx/4xx/5xx con cuerpo HTML no vacío: ¿rellena Internal las columnas del documento? | V-l |
| V2 / V-a | Semántica real de `Size` y `Transferred` en la 19.8 | G10 |
| V3 | Representación de URLs sin respuesta (código 0, texto) | V-l |
| V4 | URLs bloqueadas por robots: ¿aparecen en Internal?, ¿con qué valores?, ¿qué opción lo controla? | V-l |
| V5 | Redirecciones: fila por salto, `Redirect URL` absoluta o relativa, valores de `Redirect Type` en la 19.8 | V-l |
| V6 | `Crawl Depth` con redirecciones, sitemaps y canonicals | V-l |
| V7 | Columnas adicionales (`Title 2`, `H1-2`, `Meta Robots 2`…) con varias apariciones | V-l |
| V8 / V-e | `Meta Robots 1`: ¿incluye el nombre del bot?, ¿fusiona varias etiquetas? | G5 |
| V9 | `Address` frente a `URL Encoded Address` con URLs no ASCII | V-l |
| V10 | Recursos no HTML que aparecen en Internal según configuración | V-l |
| V11 / V-i | Formato de All Inlinks en la 19.8; "Link Origin" | G6 |
| V12 | Formato de All Outlinks; solapamiento con Inlinks | G6 |
| V13 | ¿Exports de enlaces disponibles en la versión gratuita y limitados a 500 URLs? | G6 |
| V14 | Cómo se detecta un crawl truncado por el límite de 500 URLs | G1 |
| V15 | ¿Revela el export el modo de rendering o la configuración? ([O] no) | G1 |
| V-b | Valores por defecto de la extracción (directivas, cabeceras, tiempos) | G2 |
| V-c | ¿Se puede exportar la configuración de SF en un formato legible? | G2 |
| V-d | `Status`: ¿frase recibida o texto estándar de SF? | clasificación de `Status` |
| V-f | Formato de `Meta Refresh 1` y `X-Robots-Tag 1` (¿prefijo de bot?) | G5 |
| V-g | Licencia de datos estructurados y hreflang (documentación contradictoria) | G7, G8 |
| V-h | "All Page Source": formato, separación original/renderizado, licencia | G11 |
| V-j | Informes de errores JavaScript y recursos bloqueados en la 19.8 | G3 |
| V-k | Modo Spider frente a List y su huella en el export | G1, G2 |
| V-m | Cabeceras de un export 24.x frente a la 19.8 (si se usa otra versión) | G9 |
| V-n | Celda de texto vacía: ¿elemento ausente o presente y vacío? | absence semantics |

### 12.3 Observaciones añadidas en la Round 3

| Hecho | Etiqueta |
|---|---|
| Columnas de encabezados en los 3 ficheros: solo `H1-1`, `H2-1`, `H2-2` (+ longitudes); sin `H1-2` ni H3–H6 | [O] |
| `H2-2` nunca está lleno con `H2-1` vacío (0 filas); `H2-2` = `H2-1` en 2 filas: las columnas son apariciones y conservan duplicados | [O] |
| `H1-1` = `H2-1` en 0 filas | [O] |
| Filas HTML 200 sin `H2-1`: 4; sin `H2-2`: 22; sin título o sin H1: 0 | [O] |
| Ningún texto de `Title 1`, `Meta Description 1`, `H1-1`, `H2-1`, `H2-2` tiene espacios iniciales/finales, espacios múltiples, saltos de línea ni `&nbsp;`: no hay casos para comparar la normalización de espacios de SF con la nativa | [O] |
| El 404: sin título, descripción, H1, H2, canonical, hash ni `Last Modified`; `Word Count` 0, `Size` 0, `Transferred` 0, `Response Time` 0,029 s. La fila JS 200 también tiene `Transferred` 0: `Transferred = 0` no prueba cuerpo vacío | [O] |
| Resumen de la guía de pestañas: la pestaña h1 analiza "first h1" con filtros "multiple" y "non-sequential"; h2 idem; Page Titles con filtro "multiple"; Pagination informa de `rel="next"`/`"prev"`; Directives, de meta robots y X-Robots-Tag; Canonicals, de canonical HTML y HTTP; Internal combina los datos de casi todas las pestañas salvo external, hreflang y datos estructurados | [F] (24.x, vía resumidor) |

## 13. Historial de la revisión

| Etapa | Clasificación de las 63 columnas | Estado |
|---|---|---|
| Fase 1A (`SOURCE_INVENTORY.md` A.5.1) | destinos canónicos por columna (`Page`, `Observation`, `CrawlResource.indexability`…) | **SUPERSEDED** (ADR-036 eliminó `Page`; D-1h; Round 2) |
| Análisis 1B.3b | 23 NORMALIZED · 20 RAW · 20 NOT NEEDED | SUPERSEDED |
| Round 1 (5 categorías) | 23 NORMALIZED · 4 RAW · 6 ANALYSIS · 16 TOOL-SPECIFIC · 14 NOT NEEDED | SUPERSEDED |
| Round 2 | 20 NORMALIZED · 5 RAW · 7 ANALYSIS · 15 TOOL-SPECIFIC · 16 NOT NEEDED | SUPERSEDED por la Round 3 |
| Round 3 | **9 NORMALIZED · 16 RAW · 7 ANALYSIS · 15 TOOL-SPECIFIC · 16 NOT NEEDED** | APPROVED (Round 3: PD-1…PD-10; ADR-036 A2, ADR-038); tabla completa pendiente de confirmación (OD-7) |

Cambios de Round 1 → Round 2: `Meta Robots 1` NORMALIZED → RAW; `Status` NORMALIZED → NOT NEEDED; `Crawl Depth`
NORMALIZED → ANALYSIS; `Meta Keywords 1` TOOL-SPECIFIC → NOT NEEDED; `Redirect URL`, `X-Robots-Tag 1` y
`Meta Refresh 1` pasan a NORMALIZED **condicional**; `Size` sigue RAW con semántica [VR].

Round 3 (`specifications/SF_INTEGRATION.md` §31–§33): **9 NORMALIZED · 16 RAW · 7 ANALYSIS · 15 TOOL-SPECIFIC ·
16 NOT NEEDED** (cambios aprobados en PD-1 y PD-9; H1/H2 son evidencia SEO relevante conservada en RAW). H1-1, H2-1 y H2-2 pasan a RAW (no son un prefijo en orden documental); X-Robots-Tag 1,
Meta Refresh 1, Redirect URL, rel next/prev (HTML y HTTP) y amphtml pasan a RAW hasta verificarse (ningún valor
observado; lectura de vacío dependiente de una configuración no documentada).

Correcciones al persistir este documento (re-verificación del dataset):
- columnas 100 % vacías: **17**, no 12;
- razón Size/Transferred: **4,20–8,41 (mediana 4,73)**; la Round 2 hablaba de "~6,5 veces". La conclusión (Size ≫ Transferred, en conflicto con la definición documentada) no cambia.
