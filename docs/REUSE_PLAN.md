# Plan de reutilización (Fase 1A)

> **Nota de nomenclatura (diciembre de 2026):** «GEO Gauntlet» se publicó como [ai-visibility-benchmark](https://github.com/seo-as-code/ai-visibility-benchmark) y «AI Search Diagnostic Lab» como [glassbox-ai-search](https://github.com/seo-as-code/glassbox-ai-search). Este documento conserva los nombres originales porque es un registro histórico.

> Inspección de **solo lectura**. No se ha copiado ni importado código. No se ha ejecutado
> nada que requiera credenciales. Complementa `REUSE_INVENTORY.md` (Fase 0) con una
> clasificación por capacidad.
> Confidencialidad: los scripts o datos específicos de clientes se describen de forma
> genérica, siguiendo las reglas de confidencialidad establecidas en `docs/DATA_GOVERNANCE.md`.

**Clasificación:**
- **REUSE** — se usa tal cual (o su esquema o conocimiento sin cambios);
- **ADAPTER** — se envuelve sin modificarlo;
- **REFACTOR** — la lógica sirve pero hay que reestructurarla dentro del toolkit;
- **REWRITE** — solo sirve como referencia;
- **DO NOT IMPORT** — no debe entrar.

Nota general: **ningún script de los repos existentes se puede importar como librería sin
efectos secundarios**. Resuelven rutas contra el repo padre, leen credenciales de rutas
fijas, imprimen por stdout y dependen de `pandas`. Por eso incluso los "ADAPTER" se
entienden como "envolver la **lógica** equivalente", no como `import` entre repos, que
además rompería la independencia de repositorios.

## 0. Proyecto adicional encontrado

`parent-workspace/parent-workspace-index/` (**GSC Index Monitor**, CLI) no estaba en la lista de la
especificación. Está ignorado por el git del repo padre y no tiene git propio. Implementa
sitemaps, Search Analytics por página, **URL Inspection**, auditoría en vivo y clasificación
de motivos de no indexación. Es la fuente más madura para `index.google_status`. Su README
nombra un dominio de cliente, que no se reproduce aquí.

## 1. Por capacidad

| Capacidad | Ubicación | Hallazgos (`VERIFIED_LOCAL`) | Clasificación | Requiere credenciales / servicios | Nota para la Fase 1B |
|---|---|---|---|---|---|
| GSC Search Analytics | `scripts/gsc/gsc_fetch.py` | ejecuta código **al importarse** (comprueba la clave y hace `sys.exit`); dimensiones fijas `page, query`; 30 días fijos; sin `date`, `country`, `device`, `searchAppearance` ni `dataState`; paginación correcta por `startRow` | **REWRITE** | service account (`service_account.json`) | reutilizar solo el patrón de paginación |
| GSC OAuth | `scripts/gsc/gsc_oauth.py` | token OAuth serializado en disco, en una ruta local fija | **REWRITE** | OAuth client | proveedor de credenciales inyectable; nunca pickle |
| GSC cliente (index monitor) | `parent-workspace-index/src/gsc_client.py`, `auth.py` | funciones puras que reciben `service`: `fetch_sitemaps`, `fetch_search_analytics_urls`, `inspect_url`, `reason_from_inspection`, `is_url_indexed`, `resolve_inspection_url`; `auth.py` soporta service account u OAuth y guarda el token en JSON | **ADAPTER** (inspección, sitemaps) + **REFACTOR** (auth) | GSC | mejor punto de partida para URL Inspection; la lógica de muestreo (`max_inspections`) encaja con la cuota de 2.000/día |
| Auditoría en vivo | `parent-workspace-index/src/live_auditor.py` | status, canonical, meta robots, X-Robots-Tag, title, H1, presencia en sitemap; **sin robots.txt ni límite de frecuencia** | **REFACTOR** | red | base del fetcher HTTP del native crawler |
| Clasificador de no indexación | `parent-workspace-index/src/classifier.py` | prioriza motivos P1/P2/P3 | **REFACTOR** → reglas del catálogo | — | convertir en reglas con códigos (`INDEX.*`) |
| GSC análisis | `scripts/gsc/gsc_analyze_enterprise.py`, `analisis_gsc*.py` | agregados y Excel | **REWRITE** (analyzers) | — | los cálculos pasan a analyzers con `Observation` |
| GA4 extracción | `scripts/ga4/ga4_extract.py` | `runReport` con `limit = 100000` **sin paginación** (truncado silencioso posible); **property ID por defecto escrito en el código**; dimensiones fijas | **REFACTOR** | OAuth GA4 | paginar, cobertura, sin IDs en el código |
| GA4 análisis | `scripts/ga4/ga4_analyze*.py` | `normalize_channel`, `build_page_url` | **REFACTOR** (utilidades del normalizer) | — | |
| CrUX | `scripts/crux/crux_analyze_enterprise.py` | solo `origin`; sin `formFactor`; 3 métricas; histograma leído por posición (asume 3 bins); umbrales pass/fail en el código; API key en fichero | **REFACTOR** | API key | URL + form factor; `insufficient_data`; umbrales → regla `PERF.*` del catálogo |
| Screaming Frog | `scripts/sf/sf_utils.py` | tabla de mapeo **ES→EN** de columnas (tiers 1 y 2), filtros HTML/200/indexable; pandas; `print` de avisos; rutas del repo padre. **Contrastado con un export real (interfaz ES):** 29 de sus 30 claves existen (`H1-2` no está en el export); cubre 29 de las 63 columnas; no traduce valores (`No indexable`, `Error de cliente`), no parsea la coma decimal ni rellena el hash MD5. **Contrastado con un export real en EN:** 4 de sus nombres EN no existen (`Response`→`Status`, `Near Duplicates`→`No. Near Duplicates`, `Size (Bytes)`→`Size (bytes)`, `Transferred (Bytes)`→`Transferred (bytes)`): el código actual pierde esas columnas en silencio | **REFACTOR** (extraer la tabla de mapeo como dato versionado y completarla) | licencia SF para generar exports | el normalizer mapea cabeceras **y valores** por idioma y versión; columnas requeridas frente a opcionales; ver `SOURCE_INVENTORY.md` A.5.1 |
| SF top issues | `scripts/sf/top_issues_*.py` | específico de un cliente | **DO NOT IMPORT** | — | re-expresar como reglas genéricas del catálogo |
| SF lectura y limpieza | `scripts/sf/leer_sf.py`, `limpiar_sf.py` | scripts de un solo uso | **REWRITE** | — | |
| Orquestador | `maestro_seo.py`, `scripts/maestro_analisis_enterprise.py` | secuencia de subprocess | **REWRITE** (workflow futuro) | todas | referencia del orden de pasos |
| Crawler ligero | `ai-seo-toolkit/scripts/lib/common.py` (`fetch_html`, `parse_page`, `discover_internal_urls`) | BFS de URLs internas; `is_same_domain` quita "www." con `replace` (falla con hosts que contienen "www." en otra parte); **sin robots.txt ni límite de frecuencia** | **REWRITE** | red | referencia de `parse_page` |
| Mapa semántico | `ai-seo-toolkit/scripts/modules/01_semantic_map.py` | a partir del crawl ligero | **REWRITE** (Fase 2+) | — | |
| Extracción de entidades | `ai-seo-toolkit/scripts/modules/02_entity_extraction.py` | expresión regular de palabras capitalizadas (`[A-Z][a-z]+…`): no es extracción de entidades (no reconoce tildes ni acrónimos y no desambigua) | **DO NOT IMPORT** | — | extracción real en la fase de entidades, con evaluación |
| Intención | `ai-seo-toolkit/scripts/modules/03_intent_classifier.py` | reglas regex; **si no coincide ninguna, devuelve `"mixed"`**: confunde "sin datos" con una etiqueta | **REWRITE** | — | etiquetas con provenance; "sin etiqueta" es `no_data`, nunca `mixed` |
| Gaps de contenido / competidores | `05_content_gaps.py`, `09_competitor_gap.py` | `09` descarga la home de competidores **declarados** y compara bolsas de palabras: no es un análisis competitivo basado en SERP | **DO NOT IMPORT** | red | sustituido por `COMPETITOR_MODEL.md` |
| Auditoría técnica | `07_technical_audit.py` | lee el CSV de SF con nombres ES/EN | **REWRITE** (reglas del catálogo) | — | evitar un segundo mapeo de columnas de SF (solapa con `sf_utils`) |
| Cliente OpenAI y prompts | `common.get_openai_client`, `prompts/*.txt`, `config/model.yaml` | LLM opcional (`gpt-4o-mini`) con modo de reglas si falta la clave | **DO NOT IMPORT** (Fase 5) | API key | los prompts pueden inventariarse como referencia en la Fase 5 |
| Informes | `10_action_plan.py`, `11_executive_report.py` | plantillas | **REWRITE** (reporters) | — | |
| Planner pSEO | `programmatic-seo/scripts/planner/pseo_planner.py`, `lib/pattern_rules.py` | reglas deterministas desde GSC + SF (`min_impressions`); **`avg_position` = media sin ponderar** de las posiciones de GSC (debería ponderarse por impresiones) | **REFACTOR** | — | como reglas del catálogo; corregir la ponderación |
| Specs pSEO | `programmatic-seo/templates/*.spec.yaml.example` | especificación de páginas | **REUSE** (como referencia de `Recommendation` de tipo "crear página") | — | Fase 6 |
| GEO Gauntlet: prompts | `geo-visibility-toolkit/config/prompts.yaml` | esquema `id, wave, tier, type, geo_axis, lang, persona, intent, text, target_url, difficulty` | **REUSE** (esquema de miembros de `QuerySet` de prompts) | — | los contenidos son de un cliente: **solo el esquema** |
| GEO Gauntlet: run log y scoreboard | `scripts/analyze_geo.py`, `data/runs/*run_log*.csv` | columnas `run_date, boss_id, prompt_text, engine, brand_mentioned, brand_cited, cited_domains, winner_domain, result, notes`; valores yes/no y victory/partial/defeat/ignored | **ADAPTER** (normalizer del run log → `AIVisibilityObservation`) + **REFACTOR** (scoreboard → analyzer) | — | los run logs reales contienen datos de cliente: fixtures sintéticos |
| Duplicados de prompts | `scripts/check_prompt_duplicates.py` | detección de prompts duplicados o casi duplicados | **REFACTOR** (validador de `QuerySet`) | — | |
| Crawl de inventario, informes ODS | `scripts/crawl_*.py`, `build_*_ods.py` | específicos de un cliente | **DO NOT IMPORT** | — | |
| Registro de inteligencia de mercado | `inteligencia-mercado-busqueda-generativa/plantillas/registro_medicion.csv` + `*.ejemplo.yaml` | columnas `fecha, consulta_id, texto_consulta, motor, marca_mencionada, url_citada, dominios_citados, dominio_ganador, resultado, notas` | **ADAPTER** (normalizer) + **REUSE** (plantillas de proyecto y consultas como referencia) | — | armonizar con el run log del Gauntlet (dos formatos para la misma observación) |
| AI Search Diagnostic Lab | `ai-search-diagnostic-lab/` | modelos de investigación, validación de datasets, vocabulario de evidencia | **DO NOT IMPORT** (código); **REUSE** (vocabulario y metodología) | — | ADR-008 y ADR-015 siguen vigentes |
| SERP / DataForSEO / competidores basados en SERP | — | **no existe ninguna implementación** en los repos (búsqueda de `dataforseo`, `serp`, `jetoctopus`, `uberall`, `pagespeed`, `lighthouse` sin código relevante) | **NEW** | DataForSEO | |

## 2. Solapamientos que hay que resolver en la Fase 1B

1. **Mapeo de columnas de SF** en tres sitios: `sf_utils.py`, `07_technical_audit.py` y
   `pseo_planner._load_sf`. Tiene que quedar **uno** (dato versionado en el toolkit).
2. **Crawling ligero** en dos sitios (`common.py` y `live_auditor.py`): un único native crawler nuevo.
3. **Registro de observaciones de IA** en dos formatos (run log del Gauntlet y registro de mercado): un solo modelo, dos normalizers.
4. **Autenticación de Google** en tres sitios (`gsc_oauth`, `ga4_oauth`/`ga4_extract`, `parent-workspace-index/auth.py`): un único proveedor de credenciales.

## 3. Riesgos de reutilización

- Credenciales locales en ficheros que no están bajo control de versiones. Un collector nuevo
  **no** debe leer de esas rutas. Credenciales por variable de entorno o gestor, con alias
  en `Collection.credential_alias`.
- Datos de cliente en `data/runs/`, `deliverables/` y en carpetas con nombre de cliente
  dentro de `geo-visibility-toolkit`: no se usan como fixtures.
