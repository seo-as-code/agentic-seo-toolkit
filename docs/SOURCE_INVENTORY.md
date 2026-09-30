# Inventario de fuentes (Fase 1A)

> Estado: **cerrado en la Fase 1A** (diseño aprobado; ver `DECISIONS.md` ADR-025…032). No se conecta ninguna API. Screaming Frog verificado: **19.8 gratuita**.
> Etiquetas: `VERIFIED_DOCS` (documentación oficial consultada en la Fase 1A, fuentes al
> final), `VERIFIED_LOCAL` (visto en código o datos locales), `VERIFICATION_REQUIRED`
> (no verificado: no se usa como hecho).
> La pregunta guía no es "qué API conectamos", sino **qué evidencia aporta cada fuente,
> qué preguntas permite responder y cómo entra en el modelo canónico**.

Tipos de medición (`measurement_kind`) y semántica de ausencia: `COLLECTOR_ARCHITECTURE.md` §6–§7.

---

## A. Website / crawling

### A.1 Website / HTTP (fetch directo)
> **ADR-035:** implementado como capability `http.page_fetch` de la Source `native_crawler`.
- **Aporta:** respuesta HTTP real de una URL (status, cabeceras incluidas `X-Robots-Tag`,
  `Link rel=canonical`, redirecciones, HTML).
- **Preguntas:** ¿responde? ¿qué devuelve a un cliente concreto (user-agent)? ¿qué dice el HTML?
- **Tipo:** `crawl_observation`.
- **Límites:** una petición no es un crawl; no ve lo que renderiza JavaScript (salvo que se
  añada un renderizador) ni lo que ve Googlebot (IP, UA y caché distintas).

### A.2 Native lightweight crawler
> **ADR-035:** implementado (`crawl.page_inventory`, `crawl.robots`, `crawl.sitemap`), solo adquisición, con todos
> los requisitos de abajo: robots.txt (RFC 9309), límite de frecuencia, UA identificable, límites de páginas y
> profundidad, deduplicación por URL normalizada. Stdlib, sin reutilizar código de los repos antiguos.
- **Aporta:** inventario de URLs, grafo de enlaces y on-page básico sin licencias.
- **Existe:**
  - `ai-seo-toolkit/scripts/lib/common.py`: `fetch_html`, `parse_page`, `discover_internal_urls`;
  - `parent-workspace-index/src/live_auditor.py`: status, canonical, meta robots, X-Robots-Tag, title, H1.
  - Ninguno consulta `robots.txt` antes de rastrear ni limita la frecuencia de peticiones (`VERIFIED_LOCAL`).
- **Requisito si se construye:** respetar `robots.txt`, límite de frecuencia, user-agent
  identificable, límite de páginas y profundidad, deduplicación por URL normalizada.
  **No sustituye a Screaming Frog ni a JetOctopus** en sitios medianos o grandes.
- **Tipo:** `crawl_observation`.

### A.3 Sitemap
- **Aporta:** URLs que el sitio **declara** importantes, `lastmod`, índices de sitemaps y
  alternates hreflang (si se declaran en el sitemap).
- **Preguntas:** URLs declaradas no enlazadas (huérfanas), URLs declaradas no indexables,
  URLs indexables no declaradas.
- **Existe:** `live_auditor.fetch_sitemap_urls` (index monitor), `scripts/gsc/enviar_sitemap.py` (envío), `gsc_client.fetch_sitemaps` (lista de GSC) (`VERIFIED_LOCAL`).
- **Tipo:** `crawl_observation` (declaración del sitio).
- **Ausencia:** URL fuera del sitemap = `observed` ("no declarada") solo si el sitemap se
  obtuvo completo (todos los hijos del índice).

### A.4 robots.txt
- **Aporta:** reglas de rastreo por user-agent, sitemaps declarados.
- **Preguntas:** ¿está bloqueada una URL para Googlebot o para bots de IA (GPTBot, ClaudeBot, PerplexityBot…)?
- **Tipo:** `crawl_observation` (declaración) + evaluación determinista (regla).
- **Nota:** la interpretación de Google se contrasta con `robotsTxtState` de URL Inspection (`google_interpretation`).

### A.5 Screaming Frog (fuente de crawling y extracción técnica)
- **Modo:** `import_export`. El crawl lo ejecuta un humano o un scheduler; el toolkit importa los CSV.
- **Local:** `scripts/sf/sf_utils.py` mapea columnas de la interfaz en **español** a nombres en
  inglés y define tiers. En la Fase 1A el usuario generó **dos exports reales Internal → All
  con la interfaz en español**, analizados en A.5.1 (git-ignorados en `data/sf_sample/`). Los
  demás exports y la interfaz en inglés siguen `VERIFICATION_REQUIRED`.
- **Riesgo:** los nombres de columna dependen del **idioma de la interfaz** y de la
  **versión** de SF. El normalizer debe mapear por idioma y versión y fallar de forma
  explícita ante columnas desconocidas.

**Estado de verificación por export** (detalle del export verificado en A.5.1):

| Export | Idioma de la interfaz | Verificación |
|---|---|---|
| Internal → All | ES | `VERIFIED_LOCAL` (SF 19.8 gratuita; 2 exports reales, 63 columnas) |
| Internal → All | EN | `VERIFIED_LOCAL` (SF 19.8 gratuita; 1 export real de la **misma sección** que uno de los ES: 194 de 194 URLs en común; mapeo ES↔EN posicional 63/63) |
| Bulk Export → Links → All Inlinks/Outlinks (grafo, `LinkEdge`) | — | `VERIFICATION_REQUIRED` |
| Redirect Chains | — | `VERIFICATION_REQUIRED` |
| Hreflang, Structured Data, Images | — | `VERIFICATION_REQUIRED` |
| Columnas de integraciones de SF (GSC, GA, PSI dentro del crawl) | — | `VERIFICATION_REQUIRED`. **No** se importan como si fueran de SF: se registran con la fuente original o se ignoran (evitar doble fuente) |

#### A.5.1 Export verificado: Internal → All, interfaz en español e inglés

Datos del análisis:
- tres exports reales del mismo sitio:
  - dos con la interfaz en español, de dos secciones de idioma rastreadas por separado (194 y 197 filas);
  - uno con la interfaz en **inglés**, de la misma sección que el primero (194 filas, las mismas 194 URLs);
- sin filas descuadradas;
- las cabeceras de los dos exports ES son idénticas; ES y EN tienen las mismas 63 columnas en el **mismo orden**;
- se analizó solo la estructura (nombres, tipos, tasa de relleno, formas de los valores y vocabularios propios de SF); no se copió ninguna URL ni contenido.

**Versión de SF: 19.8, versión gratuita (sin licencia)**, confirmado por el usuario (la
última disponible es la 24.3). Consecuencias:
- la versión gratuita limita el crawl (según SF, a 500 URLs) y desactiva funciones de
  configuración avanzadas. La lista exacta es `VERIFICATION_REQUIRED`. Es la explicación más
  probable de las columnas vacías de SF-7;
- entre la 19.8 y la 24.3 hay 5 versiones mayores: las columnas pueden cambiar (nombres,
  nuevas columnas). El mapeo verificado vale **para la 19.8**; cualquier otra versión se trata
  como `VERIFICATION_REQUIRED` hasta contrastarla (de ahí `tool_version` y
  `header_fingerprint` en la collection);
- la licencia también debe registrarse (`import_metadata.tool_license = free | paid`), porque
  cambia qué columnas pueden tener datos.

Hallazgos que condicionan el normalizer:

| # | Hallazgo | Consecuencia de diseño |
|---|---|---|
| SF-1 | Codificación **UTF-8 con BOM** | leer con `utf-8-sig` |
| SF-2 | **En los 3 exports 19.8 analizados** (misma máquina y mismo SO), los exports con interfaz ES usan coma decimal (`0,123`) y el EN punto (`0.123`) en `Response Time`, `Average Words Per Sentence`, `Flesch Reading Ease Score`, `Text Ratio` y `% of Total`; `HTTP Version` es `1.1` en todos [O]. **No verificado** que dependa en general del idioma de la interfaz (y no de otros factores), ni para otras versiones, exports, idiomas, máquinas o locales | parseo numérico según el **esquema de export verificado** identificado por las cabeceras (`specifications/SF_INTEGRATION.md` §34.9–§34.10); `HTTP Version` es texto. Tras normalizar el separador, los valores calculados coinciden entre EN y ES en este dataset (194/194 en las 4 columnas no volátiles) [O] |
| SF-3 | `Marca temporal del rastreo` con formato `YYYY-MM-DD HH:MM:SS` **sin zona horaria** | la `Collection` debe registrar la zona horaria de la máquina que rastreó; sin ella, el normalizer no puede producir `UtcDatetime` (los modelos rechazan fechas sin zona, que es lo correcto) |
| SF-4 | `Last Modified` es la cabecera HTTP tal cual (`Www, DD Mmm YYYY HH:MM:SS GMT`), vacía si el servidor no la envía | parsear con el formato de fecha HTTP; vacío → `no_data` (el servidor no la envía), no `not_available`, **siempre que la configuración de extracción sea conocida** (ver `specifications/SF_INTEGRATION.md` §19) |
| SF-5 | `Hash` = MD5 en hex **sin ceros a la izquierda** (valores de 31 y 30 caracteres) | rellenar con ceros hasta 32 antes de comparar o deduplicar |
| SF-6 | **Valores traducidos** (mapeo verificado URL a URL): `Indexable`↔`Indexable`, `No indexable`↔`Non-Indexable`; `Error de cliente`↔`Client Error`; `Lectura`/`Readability`: `Muy fácil`↔`Very Easy`, `Fácil`↔`Easy`, `Bastante fácil`↔`Fairly Easy`, `Normal`↔`Normal`, `Bastante difícil`↔`Fairly Hard`, `Difícil`↔`Hard` (`Muy difícil`↔`Very Hard`: `VERIFICATION_REQUIRED`, no aparece en la sección rastreada en EN). `Status` es la frase HTTP en inglés en ambos idiomas (`OK`, `Not Found`) | mapeo de **valores** por idioma → enums canónicos (`indexable` / `non_indexable`, `client_error`, `readability_band`) |
| SF-7 | **Columnas vacías al 100 %** que dependen de funciones de SF: `Link Score` (necesita el paso *Crawl Analysis*), `Semiduplicados (N.º)` y `Coincidencia de similitud más cercana` (configuración de near duplicates + Crawl Analysis), `Errores ortográficos` y `Errores gramaticales` (revisión ortográfica desactivada) | una celda vacía **no** significa "no hay". Sin la configuración del crawl no se distingue "desactivado" de "sin valor" → la `Collection` debe guardar la configuración de SF (fichero de config exportado o, como mínimo, qué funciones estaban activas). Esas columnas → `not_available` (no configurado), nunca `zero_value` |
| SF-8 | Columnas de directivas y enlaces declarados (`Meta robots 1`, `X-Robots-Tag 1`, `Meta Refresh 1`, `rel="next"/"prev"`, amphtml): 100 % vacías en este sitio | **Corregido (SF Round 2, G2):** la documentación de SF no fija qué extracciones están activas por defecto, así que una celda vacía solo es "sin directiva" si la configuración del crawl es conocida. Sin configuración, la celda vacía **no** es ausencia observada (sería `not_available(configuration_unknown)`, ADR-036 A2.1). Además, estas columnas quedan en RAW hasta verificarse (PD-9; `specifications/SF_INTEGRATION.md` §19, §33.2) |
| SF-9 | Longitudes a 0 con texto vacío (`Longitud de meta keywords 1` = 0 con `Meta Keywords 1` vacío) | la longitud es derivada: se recalcula desde el texto; el 0 de SF no se toma como observación independiente |
| SF-10 | **El conjunto de columnas depende de los datos o de la config**: `sf_utils.py` espera `H1-2`, que **no existe** en este export; `H2-2` sí existe | columnas **requeridas** frente a **opcionales**; si falta una requerida, error explícito; si falta una opcional, `not_available`; se guarda la huella de la cabecera (hash de la lista de columnas) en la collection |
| SF-11 | El export **no dice qué es**: ni tipo de export, ni versión de SF, ni configuración; el idioma de la interfaz solo se deduce de las cabeceras | la `Collection` de import declara `export_type`, `sf_version`, `crawl_timezone` y la configuración en `import_metadata` (ADR-038 A1). `ui_language` (idioma de la interfaz de SF, **no** el del sitio) **no** se declara: se deriva al identificar el esquema del export (`specifications/SF_INTEGRATION.md` §34.9). El nombre del fichero no es fiable |
| SF-12 | Incluye recursos no HTML (`application/javascript`) | `CrawlResource` para todo; `HtmlDocument` solo si hay representación HTML (ADR-036; el modelo `Page` ya no existe) |
| SF-13 | **Columnas volátiles entre crawls** (misma sección, dos crawls, distinto idioma de interfaz): `Response Time` (192/194 distintos), `Transferred (bytes)` (142/194), `Hash` (191/194 distintos incluso con relleno: el HTML del sitio cambia entre peticiones), `Crawl Timestamp`. Estables: status, indexabilidad, títulos, headings, enlaces, profundidad y tamaño | el `Hash` de SF **no sirve** para detectar cambios de contenido entre crawls en sitios con HTML dinámico; el tiempo de respuesta es una muestra puntual, no una métrica estable. Dos imports del mismo sitio nunca serán duplicados byte a byte (`duplicate_of` no aplica a crawls) |
| SF-14 | `sf_utils.py` tiene **4 nombres EN que no existen** en el export real: `Response` (real: `Status`), `Near Duplicates` (real: `No. Near Duplicates`), `Size (Bytes)` (real: `Size (bytes)`), `Transferred (Bytes)` (real: `Transferred (bytes)`) | el código existente pierde esas columnas en silencio al leer un export EN o al renombrar uno ES (`rename_columns` solo avisa). No se corrige en el repo existente (fuera de alcance); el mapeo del toolkit usa los nombres verificados |

**Mapeo de columnas (ES y EN verificados, SF 19.8; formato numérico según el esquema de export verificado, SF-2):**

> **SUPERSEDED — columna "Destino canónico propuesto".** Es la propuesta de la Fase 1A, anterior a ADR-036 y a la
> revisión de Screaming Frog. Apunta a modelos y campos que no existen (`Page`, `Observation`,
> `CrawlResource.indexability`, `status_reason`, `depth`…) y normaliza interpretaciones de SF que ADR-036 D-1h
> prohíbe normalizar (Indexability, Word Count, Hash, agregados de enlaces). **No debe usarse para implementar.**
> La clasificación vigente (RAW / NORMALIZED / ANALYSIS / TOOL-SPECIFIC / NOT NEEDED) y el mapeo candidato están en
> [`specifications/SF_INTEGRATION.md`](specifications/SF_INTEGRATION.md) §12–§13 (STATUS: BLOCKED); la evidencia, en
> [`research/SCREAMING_FROG.md`](research/SCREAMING_FROG.md). Las columnas ES/EN, tipo y formato siguen siendo válidas.

| # | ES | EN | Tipo / formato | Destino canónico propuesto (Fase 1A, SUPERSEDED) |
|---|---|---|---|---|
| 0 | Dirección | Address | URL | `CrawlResource.url` |
| 1 | Tipo de contenido | Content Type | texto (`text/html; charset=utf-8`) | `CrawlResource.content_type` (+ charset) |
| 2 | Código de respuesta | Status Code | entero | `CrawlResource.status_code` |
| 3 | Respuesta | Status | frase HTTP en inglés en ambos idiomas | `CrawlResource.status_reason` |
| 4 | Indexabilidad | Indexability | enum traducido (SF-6) | `CrawlResource.indexability` (interpretación de SF) |
| 5 | Estado de indexabilidad | Indexability Status | enum traducido (SF-6) | `CrawlResource.indexability_reason` |
| 6 | Título 1 | Title 1 | texto | `Page.title` |
| 7 | Longitud del título 1 | Title 1 Length | entero | derivado (se recalcula) |
| 8 | Ancho de píxeles del título 1 | Title 1 Pixel Width | entero | `Observation` (estimación de SF) |
| 9 | Meta description 1 | Meta Description 1 | texto | `Page.meta_description` |
| 10 | Longitud de la meta description 1 | Meta Description 1 Length | entero | derivado |
| 11 | Ancho de píxeles de la meta description 1 | Meta Description 1 Pixel Width | entero | `Observation` |
| 12 | Meta Keywords 1 | Meta Keywords 1 | texto | `Observation` (baja prioridad) |
| 13 | Longitud de meta keywords 1 | Meta Keywords 1 Length | entero | derivado |
| 14 | H1-1 | H1-1 | texto | `Page.headings["h1"]` |
| 15 | Longitud de H1-1 | H1-1 Length | entero | derivado |
| 16 | H2-1 | H2-1 | texto | `Page.headings["h2"]` |
| 17 | Longitud de H2-1 | H2-1 Length | entero | derivado |
| 18 | H2-2 | H2-2 | texto | `Page.headings["h2"]` |
| 19 | Longitud de H2-2 | H2-2 Length | entero | derivado |
| 20 | Meta robots 1 | Meta Robots 1 | texto (vacío: ver SF-8) | `Observation` (directivas) |
| 21 | X-Robots-Tag 1 | X-Robots-Tag 1 | texto | `Observation` (directivas) |
| 22 | Meta Refresh 1 | Meta Refresh 1 | texto | `Observation` |
| 23 | Elemento de enlace canónico 1 | Canonical Link Element 1 | URL | `Page.canonical` |
| 24 | rel="next" 1 | rel="next" 1 | URL | `Observation` (paginación) |
| 25 | rel="prev" 1 | rel="prev" 1 | URL | `Observation` (paginación) |
| 26 | HTTP rel="next" 1 | HTTP rel="next" 1 | URL | `Observation` |
| 27 | HTTP rel="prev" 1 | HTTP rel="prev" 1 | URL | `Observation` |
| 28 | Elemento de enlace amphtml | amphtml Link Element | URL | `Observation` |
| 29 | Tamaño (bytes) | Size (bytes) | entero (estable) | `Observation` (`crawl_observation`) |
| 30 | Transferido (bytes) | Transferred (bytes) | entero (**volátil**, SF-13) | `Observation` |
| 31 | Recuento de palabras | Word Count | entero | `Page.word_count` |
| 32 | Número de oraciones | Sentence Count | entero | `Observation` (legibilidad) |
| 33 | Media de palabras por oración | Average Words Per Sentence | decimal (`,` ES / `.` EN) | `Observation` |
| 34 | Puntuación de facilidad de lectura de Flesch | Flesch Reading Ease Score | decimal | `Observation` (si SF adapta la fórmula al idioma del **contenido**: `VERIFICATION_REQUIRED`; no depende del idioma de la interfaz) |
| 35 | Lectura | Readability | enum traducido (SF-6) | `Observation` (`readability_band`) |
| 36 | Proporción de texto | Text Ratio | decimal | `Observation` |
| 37 | Nivel de profundidad | Crawl Depth | entero | `CrawlResource.depth` |
| 38 | Profundidad de carpeta | Folder Depth | entero | derivado de la URL |
| 39 | Link Score | Link Score | vacío sin Crawl Analysis | `Observation` (`not_available` si no se ejecutó) |
| 40 | Enlaces internos | Inlinks | entero | `Page.internal_links_in` |
| 41 | Enlaces internos únicos | Unique Inlinks | entero | `Observation` |
| 42 | Enlaces JS únicos | Unique JS Inlinks | entero | `Observation` |
| 43 | % del total | % of Total | decimal | `Observation` |
| 44 | Enlaces salientes | Outlinks | entero | `Page.internal_links_out` |
| 45 | Enlaces salientes únicos | Unique Outlinks | entero | `Observation` |
| 46 | Enlaces salientes JS únicos | Unique JS Outlinks | entero | `Observation` |
| 47 | Enlaces salientes externos | External Outlinks | entero | `Observation` |
| 48 | Enlaces salientes externos únicos | Unique External Outlinks | entero | `Observation` |
| 49 | Enlaces salientes JS externos únicos | Unique External JS Outlinks | entero | `Observation` |
| 50 | Coincidencia de similitud más cercana | Closest Similarity Match | vacío sin config y análisis | `Observation` (`not_available` si no configurado) |
| 51 | Semiduplicados (N.º) | No. Near Duplicates | vacío sin config y análisis | `Observation` (`not_available` si no configurado) |
| 52 | Errores ortográficos | Spelling Errors | vacío sin config | `Observation` (`not_available` si no configurado) |
| 53 | Errores gramaticales | Grammar Errors | vacío sin config | `Observation` (`not_available` si no configurado) |
| 54 | Hash | Hash | MD5 hex sin ceros iniciales (**volátil**, SF-13) | `Page.content_hash` (normalizado a 32; no usar para detectar cambios) |
| 55 | Tiempo de respuesta | Response Time | decimal (**volátil**); unidad: segundos según SF (`VERIFICATION_REQUIRED`) | `Observation` (`crawl_observation`, no confundir con TTFB de campo) |
| 56 | Last Modified | Last Modified | fecha HTTP | `Observation` |
| 57 | URL de redirección | Redirect URL | URL | `CrawlResource.redirect_target` |
| 58 | Tipo de redirección | Redirect Type | texto | `CrawlResource.redirect_type` |
| 59 | Cookies | Cookies | texto | `Observation` |
| 60 | Versión HTTP | HTTP Version | texto (`1.1`) | `Observation` |
| 61 | Dirección codificada de URL | URL Encoded Address | URL | `CrawlResource.url_encoded` |
| 62 | Marca temporal del rastreo | Crawl Timestamp | `YYYY-MM-DD HH:MM:SS` sin zona, igual en ambos idiomas | `CrawlResource.observed_at` (con la zona de la collection) |

Cobertura de `sf_utils.py` frente a los exports reales: 29 de sus 30 claves en español existen
(falta `H1-2`); 34 columnas del export no están en `sf_utils.py`; 4 de sus nombres EN son
incorrectos (SF-14).

- **Qué NO puede detectar SF directamente:** qué rastrea Googlebot de verdad (logs), qué
  indexa Google (interpretación de Google), tráfico o demanda, ni datos de campo.

### A.6 JetOctopus (crawler + logs + integración GSC/GA)
**No sustituye a Screaming Frog.** Aporta dos cosas que SF no tiene: **logs** y la
**combinación crawl × logs × GSC** a escala.

| Capacidad | Qué aporta | Verificación |
|---|---|---|
| crawling | crawl cloud a escala, segmentos, datatables | `VERIFIED_DOCS` (marketing, guía de API) |
| logs | 40+ tipos de crawler, incluidos Googlebot, Bingbot, GPTBot, ClaudeBot y PerplexityBot; verificación por DNS inverso; visitas por URL y bot; status servidos a bots; frecuencia de rastreo en el tiempo | `VERIFIED_DOCS` (página del log analyzer) |
| actividad de Googlebot | páginas huérfanas visitadas por bots; páginas de la estructura **no visitadas**; presupuesto de rastreo gastado en URLs no deseadas; cadenas de redirección vistas por bots | `VERIFIED_DOCS` |
| fuentes de logs | Nginx, Cloudflare, CloudFront, Google Cloud CDN, Fastly, Vercel, Akamai, Apache, Shopify, Azure Front Door, exportación diaria, subida manual | `VERIFIED_DOCS` |
| indexation | cruce con GSC ("GSC on steroids") | integración `VERIFIED_DOCS` (existe); campos `VERIFICATION_REQUIRED` |
| GA4 | integración | `VERIFICATION_REQUIRED` (qué datos y granularidad) |
| API | clave por usuario; crear o ejecutar crawls, datos de crawl, charts, datatables, exports. **Si expone datos de logs por API: no consta** | `VERIFICATION_REQUIRED` (doc: `api.jetoctopus.com/doc.html`) |
| límites, plan y retención de logs | no constan | `VERIFICATION_REQUIRED` |

**Problemas que JetOctopus detecta y SF no puede detectar directamente:**
- URLs que Googlebot rastrea y no están en la estructura (huérfanas activas);
- URLs importantes de la estructura **nunca** visitadas por Googlebot;
- desperdicio de presupuesto de rastreo (parámetros, facetas);
- status reales servidos a bots (5xx intermitentes que un crawl puntual no ve);
- frecuencia de rastreo por sección y su evolución (p. ej. tras una migración);
- actividad de bots de IA (entrada a la capa GEO: ¿los rastreadores de IA acceden al contenido?).

Tipos: `crawl_observation` (crawl) y `log_observation` (logs). No se mezclan.

---

## B. Google first-party

### B.1 Google Search Console — Search Analytics (`VERIFIED_DOCS`)
- **Dimensiones:** `query`, `page`, `country`, `device`, `searchAppearance`, `date` y `hour`.
- **`type`:** `web` (por defecto), `image`, `video`, `news`, `discover`, `googleNews`.
- **`dataState`:** `final` (por defecto), `all` (incluye datos frescos), `hourly_all`.
- **`aggregationType`:** `auto`, `byPage`, `byProperty`, `byNewsShowcasePanel` (con restricciones).
- **Métricas:** `clicks`, `impressions`, `ctr` (0–1), `position` (media).
- **Paginación:** `rowLimit` ≤ 25.000, `startRow`.
- **Metadatos:** `responseAggregationType`, `metadata.first_incomplete_date` / `first_incomplete_hour`.
- **Cuotas:** 1.200 QPM por sitio y por usuario; 40.000 QPM y 30M QPD por proyecto; cuota de
  carga en tramos de 10 minutos y diarios (las más caras: agrupar o filtrar por page **y** query).
- **Limitaciones de cobertura:**
  - la documentación dice literalmente que la API "no garantiza devolver todas las filas, sino las principales";
  - las consultas anonimizadas no aparecen como filas: la suma por query es menor que el total de la propiedad (`VERIFICATION_REQUIRED`: redacción exacta en la documentación de Google);
  - el límite concreto de "50.000 filas por día y tipo de búsqueda" que suele citarse **no aparece** en la página de límites consultada (`VERIFICATION_REQUIRED`);
  - el histórico es de unos 16 meses (`VERIFICATION_REQUIRED`).
- **Ausencia (crítico):**
  - una query o página sin fila = `no_data`, **no** `zero_value`;
  - `zero_value` solo cuando la fila existe con `clicks = 0`;
  - `truncated = true` si se llegó a la última página con filas completas o si la fuente declara "top rows" (`source_top_rows_only`);
  - los días posteriores a `first_incomplete_date` son `partial`.
- **Existe:**
  - `scripts/gsc/gsc_fetch.py`: `page × query`, 30 días fijos, sin `date`, `country` ni `device`, sin `dataState`;
  - `parent-workspace-index/src/gsc_client.py`: sitemaps, Search Analytics por página, URL Inspection (`VERIFIED_LOCAL`).
- **Tipo:** `search_reported`.

### B.2 URL Inspection (`VERIFIED_DOCS` cuotas; `VERIFIED_LOCAL` uso)
- **Aporta:** la **interpretación de Google** de una URL: estado de indexación y cobertura,
  canonical elegido por Google frente al declarado, estado de robots.txt, estado de fetch,
  último rastreo y rastreado como (campos usados en el index monitor: `indexStatusResult`…).
  Campos exactos de la respuesta: `VERIFICATION_REQUIRED` contra la referencia.
- **Cuotas:** 2.000 QPD y 600 QPM por sitio. Obliga a **muestrear** (prioridad: URLs con tráfico, plantillas, discrepancias SF ↔ GSC).
- **Tipo:** `google_interpretation`. Nunca se confunde con la indexabilidad de SF (`crawl_observation`).

### B.3 Google Analytics 4
- **Aporta:** comportamiento en el sitio (sesiones, usuarios, vistas, fuente/medio, landing pages).
- **Existe:** `scripts/ga4/ga4_extract.py` (Data API `runReport`, `date × sessionSourceMedium ×
  pagePath × pageTitle`, `limit = 100000` **sin paginar**: posible truncado silencioso;
  **property ID por defecto escrito en el código**, a eliminar) (`VERIFIED_LOCAL`).
- **Límites:** cuotas por "tokens" de la Data API, umbrales de datos y "(other)" en alta
  cardinalidad (`VERIFICATION_REQUIRED`).
- **Tipo:** `analytics`. Solo agregados (ver `DATA_GOVERNANCE.md`).

### B.4 Google Business Profile
- **Performance API** (`VERIFIED_DOCS`): `locations.fetchMultiDailyMetricsTimeSeries`
  (`dailyMetrics[]`, `dailyRange`; ejemplos `WEBSITE_CLICKS`, `CALL_CLICKS`) y
  `locations.searchkeywords.impressions.monthly`. Scope `business.manage`. Lista completa de
  `DailyMetric`: `VERIFICATION_REQUIRED`.
- **Ficha, reviews, Q&A, posts:** APIs de Business Profile (`VERIFICATION_REQUIRED`: versión
  vigente y estado de la API de Q&A).
- **Requisito:** acceso de gestión a la ficha (propietario o manager). Sin acceso, alternativa
  observacional: DataForSEO Business Data (`VERIFIED_DOCS`, endpoints).
- **Tipos:** `listing_observation` (ficha), `search_reported` (performance).

---

## C. Google performance y validación

| Capa | Fuente | Qué produce | Tipo |
|---|---|---|---|
| **FIELD DATA** | CrUX API (`VERIFIED_DOCS`) | por `origin` o `url` y `formFactor` (`DESKTOP`, `PHONE`, `TABLET` u omitido = todos): histogramas y p75 de `largest_contentful_paint`, `interaction_to_next_paint`, `cumulative_layout_shift`, `first_contentful_paint`, `experimental_time_to_first_byte`, `round_trip_time` (+ `navigation_types`, `form_factors`…). Media móvil de 28 días, actualización diaria ~04:00 UTC, `collectionPeriod`, `urlNormalizationDetails`. 150 QPM por proyecto | `field` |
| FIELD DATA (histórico) | CrUX History API `queryHistoryRecord` (`VERIFIED_DOCS` existencia; periodos y cadencia `VERIFICATION_REQUIRED`) | series de periodos de recogida | `field` |
| FIELD DATA (vía PSI) | PSI `loadingExperience` / `originLoadingExperience` (`VERIFICATION_REQUIRED` campos exactos) | los mismos datos de CrUX, vistos a través de PSI | `field` |
| **LAB DATA** | Lighthouse (CLI o librería) y PSI `lighthouseResult` (`VERIFICATION_REQUIRED` campos y cuotas de PSI) | puntuaciones, auditorías y métricas de laboratorio en un entorno simulado (throttling, dispositivo emulado) | `lab` |
| **GOOGLE INTERPRETATION** | URL Inspection (B.2) | cómo Google trata la URL | `google_interpretation` |
| **STRUCTURED DATA VALIDATION** | Rich Results Test / Schema Markup Validator: sin API pública verificada (`VERIFICATION_REQUIRED`). Alternativas: `richResultsResult` dentro de URL Inspection (`VERIFICATION_REQUIRED`) o validación local contra schema.org | elegibilidad y errores de datos estructurados | `validation` |

**Reglas:**
- PSI devuelve campo **y** laboratorio en un solo raw: un normalizer produce dos familias de `Observation` distintas.
- **Insuficiencia de datos en CrUX:** cuando no hay suficiente tráfico, la API responde que
  no hay registro. Se modela como `insufficient_data`, nunca como métrica "buena" ni 0
  (`VERIFICATION_REQUIRED`: código y mensaje exactos de la respuesta).
- **Existe:** `scripts/crux/crux_analyze_enterprise.py`. Solo `origin`, sin `formFactor`, 3
  métricas; umbrales pass/fail codificados (2.500 ms, 200 ms, 0,1), que deberían ser una
  regla del catálogo (`VERIFIED_LOCAL`).

---

## D. Search intelligence
DataForSEO y otros proveedores de SERP: ver `SEARCH_INTELLIGENCE.md` (tabla de capabilities §7).

## E. Web search / external intelligence
- **Función:** encontrar **evidencia externa**: menciones de la marca o entidad, fuentes
  de terceros, citas, reviews, información de competidores, contexto de mercado, apoyo (o
  contradicción) a afirmaciones sobre la entidad.
- **Distinción clave:**

| | SERP DATA | WEB EVIDENCE |
|---|---|---|
| unidad | SERP e items (rank, tipo) | documento externo y fragmento |
| pregunta | ¿quién aparece y dónde? | ¿qué dicen de la entidad y dónde? |
| fuente | proveedor SERP | proveedor de búsqueda web + fetch del documento |
| `measurement_kind` | `serp_observation` | `web_evidence` |
| evidencia | posición en un contexto | texto citado + URL + fecha de obtención |

- Una búsqueda web **no sustituye** a DataForSEO: sus rankings no son una SERP de Google en
  un contexto controlado.
- **Proveedor:** sin decidir (D-4). Opciones a evaluar: una API de búsqueda web (Bing/Brave/…)
  o la SERP de DataForSEO como descubrimiento + fetch propio. Todas `VERIFICATION_REQUIRED`
  (términos de uso, coste, cobertura).
- **Modelo:** el documento obtenido es un `RawArtifact`; el fragmento relevante es una
  `Observation` (`web_evidence`) con `locator` (URL, selector o posición del texto) y una
  `Evidence` que la cita. El `Entity` de la Fase 0 enlaza esas evidencias
  (`EntityRelationship.evidence_ids`).

## F. Local / entity

### F.1 Google Business Profile
Ver B.4.

### F.2 Uberall
- **Qué es:** plataforma multi-ubicación que **sincroniza** los datos de ubicaciones con
  directorios y recoge reviews e insights. Es fuente de ubicaciones, fichas por directorio
  (estado de sincronización), reviews ("data points"), respuestas e insights agregados.
- **Verificado (`VERIFIED_DOCS`):**
  - autenticación con access token (se refresca cada 30 minutos de uso) o private key `X-API-KEY`;
  - producción `https://uberall.com/api/` y sandbox `https://sandbox.uberall.com/api/`. El sandbox **no está conectado a directorios** (sin sync, sin reviews) y se reinicia cada 2 semanas;
  - endpoint `/api/locations`;
  - según resultados de búsqueda: `GET /dashboard/insights-data` (insights), `GET /datapoints` y `POST /datapoints/{id}/reply/...` (reviews y respuestas), Storefinder API.
- **`VERIFICATION_REQUIRED`:**
  - estado de listings por directorio;
  - Q&A;
  - campos de insights (vistas, clics, rutas…);
  - límites de uso;
  - qué directorios cubre el plan del cliente.
- **Contribución a la cadena:**

```text
ENTITY (Entity: nombre, identificadores, sameAs)
   ↓
LOCAL PRESENCE (Listing por directorio: NAP, categorías, horario, URL, estado de sync)
   ↓
EXTERNAL EVIDENCE (reviews, respuestas, Q&A, menciones en directorios)
   ↓
ENTITY CONSISTENCY (observaciones: coincidencia de NAP entre listings, web, schema y GBP)
   ↓
AI VISIBILITY (hipótesis a medir, no a presuponer: la consistencia y la presencia en
               directorios citados por los motores de IA se correlacionan con menciones o citas)
```

- **Importante:** Uberall informa del **estado que Uberall conoce** (lo que sincronizó); la
  ficha real publicada en cada directorio puede diferir. Para comprobarla hace falta una
  observación independiente (SERP local, Business Data o fetch del directorio).

### F.3 Reviews, listings y directorios locales
- **Fuentes:** GBP, Uberall, DataForSEO Business Data (Google reviews, Trustpilot,
  Tripadvisor, business listings), fetch directo de directorios.
- **Modelo:** `Listing` (propuesto, D-2) + `Observation`s agregadas (rating, recuento, distribución, velocidad).
- **PII:** los nombres de autores de reviews **no se almacenan** salvo necesidad justificada.

## G. AI visibility
- **Fuentes:**
  - GEO Gauntlet (manual o semiautomático, `geo-visibility-toolkit`, `VERIFIED_LOCAL`: run log `run_date, boss_id, prompt_text, engine, brand_mentioned, brand_cited, cited_domains, winner_domain, result, notes`);
  - registro de inteligencia de mercado (`fecha, consulta_id, texto_consulta, motor, marca_mencionada, url_citada, dominios_citados, dominio_ganador, resultado, notas`);
  - DataForSEO AI Optimization (API o scraping de la interfaz);
  - proveedores LLM (Fase 5).
- **Qué debe entrar en el modelo** (`AIVisibilityObservation` ya lo cubre en su mayor parte):
  - prompt y versión, motor, modelo o versión, modo (`api` | `ui_scrape` | `manual`), país e idioma, repetición;
  - texto de la respuesta (raw);
  - entidades mencionadas con posición y contexto;
  - citas (URL, dominio, posición, entidad);
  - recomendaciones explícitas;
  - sentimiento con base declarada;
  - visibilidad.
- **Lo que falta** (propuestas menores para una fase posterior):
  - `mode` (API frente a interfaz);
  - `collection_id`;
  - `answer_extractable_claims[]` (afirmaciones sobre la entidad extraídas de la respuesta, para consenso y exactitud), que requiere extracción y por tanto la Fase 5.
- **Métricas posteriores:** visibilidad, share of voice, citas, recomendaciones, visibilidad
  de entidad, extractability, consenso entre motores y repeticiones, evidencia citada,
  presencia de competidores en respuestas de IA. **Todas con denominador y repeticiones
  explícitos.**
- **AI Search Diagnostic Lab:** aporta metodología y vocabulario (necesidad → query →
  recuperación → evidencia → generación; `EvidenceAnnotation`). **No se importa ni se copia
  código** (ADR-008, ADR-015).

---

## Fuentes consultadas (Fase 1A)

- GSC Search Analytics query: https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- GSC usage limits: https://developers.google.com/webmaster-tools/limits
- CrUX API: https://developer.chrome.com/docs/crux/api
- GBP Performance API: https://developers.google.com/my-business/reference/performance/rest/v1/locations/fetchMultiDailyMetricsTimeSeries
- JetOctopus API guide: https://jetoctopus.com/how-to-guide-for-using-the-jetoctopus-api/
- JetOctopus log analyzer: https://jetoctopus.com/log-analyzer/
- Uberall API quickstart: https://docs.uberall.com/guides/quickstart
- Resultados de búsqueda sobre endpoints de Uberall (insights, datapoints): https://docs.uberall.com/apis/swagger/dashboard/get_dashboard_insights_data.md , https://docs.uberall.com/guides/reputation-management.md
- DataForSEO: ver `SEARCH_INTELLIGENCE.md`
