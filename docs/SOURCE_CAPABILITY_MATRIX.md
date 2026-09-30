# Matriz source × capability (Fase 1A)

> Estado: **cerrado en la Fase 1A** (prioridades aprobadas). Nada implementado.
> - **Priority:** prioridades **aprobadas** para la Fase 1B (P0, P1, P2 = otras fuentes que se incorporen después). En la tabla §1, la prioridad es la de la **fuente**; "· secundaria" marca capabilities de esa fuente que no forman parte de su primer alcance.
> - **Credenciales:** ninguna credencial externa es requisito actual. Todo collector o adapter se valida primero con fixtures, exports o datos de prueba (`COLLECTOR_ARCHITECTURE.md` §2, principio 8).
> - **Reuse strategy:** según `REUSE_PLAN.md` (REUSE / ADAPTER / REFACTOR / REWRITE / DO NOT IMPORT / NEW).
> - **Verification:** `VERIFIED_DOCS` / `VERIFIED_LOCAL` / `VERIFICATION_REQUIRED`.
> - **ADR-035 (1B.2):** "Website/HTTP" y "Native crawler" son **una sola Source**, `native_crawler` (`SourceType.CRAWLER`), con las capabilities `http.page_fetch`, `crawl.page_inventory`, `crawl.robots` y `crawl.sitemap`. Collector implementado: `NativeCrawler` (solo adquisición; normalizers pendientes de D-1).
> - **Canonical:** modelos propuestos en `COLLECTOR_ARCHITECTURE.md` §8 (Observation, Collection, RawArtifact, CrawlResource, LinkEdge, Listing, SERP, SERPResult…). **ADR-036:** `LinkEdge` es una estructura interna de análisis (no un modelo persistido) y `Page` ya no existe; los snapshots de crawl son `CrawlResource` + `HtmlDocument` (+ `Link`). `Observation` sigue diferida (ADR-029).

## 0. Prioridades aprobadas (resumen)

| Source | Capability | Priority | Acquisition method | Fixture possible | Real credentials required |
|---|---|---:|---|---|---|
| Native crawler (`native_crawler`) · `http.page_fetch` | HTTP/page data | P0 | HTTP | Sí | No |
| Native crawler (`native_crawler`; antes "Website / HTTP") | `http.page_fetch` | URL, user-agent, límites | status, cabeceras (`X-Robots-Tag`, `Link`), redirecciones, HTML | URL × petición | HTML + cabeceras | `CrawlResource`, `HtmlDocument` (ADR-036), `Observation` (`crawl_observation`) | `NativeCrawler` (implementado, ADR-035) | `HttpExchangeNormalizer` (implementado, ADR-036) | **P0** | `parent-workspace-index/src/live_auditor.py`; `ai-seo-toolkit/scripts/lib/common.py` (`fetch_html`) | REFACTOR (`live_auditor`) / REWRITE (`common`) | `VERIFIED_LOCAL` |
| Native crawler (`native_crawler`) · `crawl.*` | Crawl | P0 | Internal | Sí | No |
| GSC | Search performance | P0 | API/export | Sí | Posteriormente |
| GA4 | Analytics | P0 | API/export | Sí | Posteriormente |
| Screaming Frog | Crawl/export | P0 | Export | Sí (exports reales 19.8 gratuita verificados) | No para diseño (licencia de pago no requerida) |
| CrUX | UX field data | P0 | API | Sí | Posteriormente |
| PSI | Performance | P1 | API | Sí | Posteriormente |
| Lighthouse | Performance | P1 | Local/tool | Sí | No |
| URL Inspection | Index status | P1 | API | Sí | Posteriormente |
| DataForSEO | SERP/search intelligence | P1 | API | Sí | Sí (no disponible todavía; no bloquea) |
| Web Search | External evidence | P1 | Provider abstraction | Sí | Depende del proveedor (D-4) |
| JetOctopus | Crawl/search data | P1 | API/export | Sí | Sí (no disponible todavía; no bloquea) |
| GBP | Local/entity | P1 | API | Sí | Sí (no disponible todavía; no bloquea) |
| Uberall | Listings/local | P1 | API | Sí | Sí (no disponible todavía; no bloquea) |
| Otras (GEO Gauntlet run log, registro de mercado, Rich Results, proveedores LLM…) | varias | P2 | varias | Sí | según fuente |

Esta tabla **no** obliga a disponer hoy de ninguna credencial.

## 1. Fuentes

| Source | Capability | Input | Output | Granularity | Raw | Canonical Model | Collector | Normalizer | Priority | Existing Implementation | Reuse Strategy | Verification |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GSC | `search.performance` | propiedad, fechas, dimensiones (`query`, `page`, `country`, `device`, `searchAppearance`, `date`, `hour`), `type`, `dataState`, filtros | filas `keys[]` + `clicks`, `impressions`, `ctr`, `position` | fila por combinación de dimensiones; día u hora | JSON por página (`rowLimit` ≤ 25k) | `SearchPerformance` (+ `Observation`) | `GscSearchAnalyticsCollector` | `GscSearchAnalyticsNormalizer` | **P0** | `scripts/gsc/gsc_fetch.py`; `parent-workspace-index/src/gsc_client.py` | REWRITE collector; REUSE conocimiento (paginación) | `VERIFIED_DOCS` |
| GSC | `search.performance` (export CSV de la interfaz) | CSV exportado | tablas agregadas | según export | CSV | `SearchPerformance` | import | `GscCsvNormalizer` (existe, slice de la Fase 0) | **P0** | `normalizers/gsc_csv.py` (Fase 0) | REUSE (ampliar columnas de la interfaz ES/EN) | `VERIFIED_LOCAL` |
| GSC | `index.sitemaps` | propiedad | sitemaps enviados, estado, errores | sitemap | JSON | `Observation` | `GscSitemapsCollector` | idem | P0 · secundaria | `gsc_client.fetch_sitemaps` | ADAPTER | `VERIFIED_LOCAL`; campos `VERIFICATION_REQUIRED` |
| URL Inspection | `index.google_status` | URL + propiedad | `indexStatusResult` (cobertura, canonical de Google, robots, fetch, último rastreo…) | URL × momento | JSON por URL | `Observation` (`google_interpretation`) | `UrlInspectionCollector` (muestreo; 2.000/día por sitio) | idem | **P1** | `gsc_client.inspect_url`, `reason_from_inspection`, `is_url_indexed` | ADAPTER + REFACTOR | cuotas `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| GA4 | `analytics.behavior` | property, dimensiones, métricas, fechas | filas agregadas | fila × fecha | JSON `runReport` paginado | `AnalyticsData` | `Ga4Collector` | `Ga4Normalizer` | **P0** | `scripts/ga4/ga4_extract.py` | REFACTOR (paginación, quitar property por defecto) | `VERIFIED_LOCAL`; límites `VERIFICATION_REQUIRED` |
| CrUX | `perf.field` | `origin` o `url`, `formFactor`, métricas | histogramas, p75, `collectionPeriod` | origin/URL × form factor × ventana de 28 días | JSON | `Observation` (`field`) | `CruxCollector` | `CruxNormalizer` | **P0** | `scripts/crux/crux_analyze_enterprise.py` | REFACTOR (URL-level, form factors, `insufficient_data`) | `VERIFIED_DOCS` |
| CrUX History | `perf.field.history` | idem | series de periodos | idem × periodo | JSON | `Observation` (`field`) | `CruxHistoryCollector` | idem | P0 · secundaria | — | NEW | existencia `VERIFIED_DOCS`; detalle `VERIFICATION_REQUIRED` |
| PageSpeed Insights | `perf.lab` + `perf.field` | URL, estrategia (mobile/desktop), categorías | `lighthouseResult` (lab) + `loadingExperience` (field) | URL × estrategia × momento | JSON | `Observation` ×2 familias (`lab`, `field`) | `PsiCollector` | `PsiNormalizer` (divide por `measurement_kind`) | **P1** | — | NEW | `VERIFICATION_REQUIRED` (campos, cuotas) |
| Lighthouse | `perf.lab` | URL, config, dispositivo emulado | informe JSON | URL × config × ejecución | JSON | `Observation` (`lab`) | `LighthouseRunner` (proceso local) | `LighthouseNormalizer` | **P1** | — | NEW | `VERIFICATION_REQUIRED` (versión, Node en el entorno) |
| Rich Results / schema validation | `structured_data.validation` | URL o HTML | elegibilidad y errores | URL × momento | JSON/HTML | `Observation` (`validation`) | por decidir | — | P2 | — | NEW | `VERIFICATION_REQUIRED` (sin API pública verificada) |
| Screaming Frog | `crawl.page_inventory`, `crawl.onpage`, `crawl.response` | export Internal → All (CSV UTF-8 con BOM) + metadatos declarados (tipo de export, versión de SF, idioma de la interfaz, zona horaria, config del crawl) | 63 columnas por URL (interfaces ES y EN) | URL × crawl | CSV por export | `CrawlResource`, `HtmlDocument` (ADR-036); solo las columnas NORMALIZED de `specifications/SF_INTEGRATION.md` §12 (STATUS: BLOCKED) | `ScreamingFrogImport` (import, no API; **no autorizado**) | `ScreamingFrogNormalizer` (**no autorizado**; cabeceras y valores por idioma, columnas opcionales, contexto de `import_metadata`; `Hash` es TOOL-SPECIFIC y no se normaliza) | **P0** | `scripts/sf/sf_utils.py` (29 de 63 columnas) | REFACTOR (extraer la tabla de mapeo; sin pandas en el paquete) | interfaces ES y EN: `VERIFIED_LOCAL` para SF 19.8 gratuita (exports reales, mapeo 63/63, `SOURCE_INVENTORY.md` A.5.1); otras versiones y licencia de pago: `VERIFICATION_REQUIRED` |
| Screaming Frog | `crawl.link_graph` | export All Inlinks/Outlinks | ocurrencias de enlace origen→destino | ocurrencia | CSV | contenedor **por decidir** (ADR-036 D-1c; `LinkEdge` solo se construye en análisis) | idem | idem | P0 · secundaria | — | NEW | `VERIFICATION_REQUIRED` (V11–V13) |
| Screaming Frog | `crawl.hreflang`, `crawl.structured_data`, `crawl.images` | exports específicos | por URL | URL | CSV | `HtmlDocument`, `Observation` | idem | idem | P0 · secundaria | — | NEW | `VERIFICATION_REQUIRED` |
| Native crawler | `crawl.page_inventory` (ligero), `crawl.robots`, `crawl.sitemap` | origin, límites, UA | HTML, cabeceras, sitemap, robots | URL × fetch | HTML/XML/TXT | `CrawlResource`, `HtmlDocument`, `Observation` | `NativeCrawler` (implementado, ADR-035) | `HttpExchangeNormalizer` (implementado, ADR-036); `SitemapNormalizer`, `RobotsNormalizer` (pendientes) | **P0** | `ai-seo-toolkit/scripts/lib/common.py`; `parent-workspace-index/src/live_auditor.py` | REWRITE (sin robots.txt ni límite de frecuencia) | `VERIFIED_LOCAL` |
| JetOctopus | `crawl.*` | proyecto JetOctopus, crawl | datatables y exports | URL × crawl | CSV/JSON | `CrawlResource`, `Observation` | `JetOctopusImport` o API | `JetOctopusNormalizer` | **P1** | — | NEW | API `VERIFICATION_REQUIRED` |
| JetOctopus | `log.bot_activity` | logs integrados en JetOctopus | visitas por URL y bot, status servidos, frecuencia | URL × bot × día | CSV/JSON | `Observation` (`log_observation`) | idem | idem | **P1** | — | NEW | capacidades `VERIFIED_DOCS`; acceso por API `VERIFICATION_REQUIRED` |
| JetOctopus | cruce `index.*` (GSC) | integración GSC | segmentos crawl × GSC | URL | CSV | `Observation` | idem | idem | P1 · secundaria | — | NEW | `VERIFICATION_REQUIRED` |
| DataForSEO | `serp.snapshot` | keyword, ubicación, idioma, dispositivo, OS, depth, se_domain | `items[]` tipados con rank | query × contexto × momento | JSON por tarea | `SERP`, `SERPResult` | `DataForSeoSerpCollector` | `DataForSeoSerpNormalizer` | **P1** | — | NEW | `VERIFIED_DOCS` |
| DataForSEO | `search.demand` | ≤1.000 keywords, ubicación, idioma, fechas | `search_volume`, `monthly_searches[]`, competencia, CPC | keyword × ubicación × mes | JSON | `Observation` (`third_party_estimate`) | `DataForSeoKeywordsCollector` | idem | P1 · secundaria | — | NEW | `VERIFIED_DOCS` |
| DataForSEO | `search.market_estimate` (Labs: ranked keywords, competidores, intersecciones, tráfico, intención) | dominio o keywords | datos de la base del proveedor | dominio o keyword | JSON | `Observation` (`third_party_estimate`); `SearchQuery.intent_labels` | `DataForSeoLabsCollector` | idem | P1 · secundaria | — | NEW | endpoints `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| DataForSEO | `local.listing`, `local.reviews` (Business Data) | negocio, ubicación | ficha y reviews (Google, Trustpilot, Tripadvisor) | negocio | JSON | `Listing`, `Observation` | `DataForSeoBusinessCollector` | idem | P1 · secundaria | — | NEW | endpoints `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| DataForSEO | `ai.answer` / `ai.mentions` (AI Optimization) | prompt o keyword | respuestas de LLM (API o interfaz), agregados de menciones | prompt × motor | JSON | `AIVisibilityObservation`, `Observation` | posterior | posterior | P1 · secundaria | — | NEW | existencia `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| Web Search | `web.mention`, `web.evidence` | query de entidad o marca | resultados + documentos | documento × momento | JSON + HTML | `RawArtifact`, `Observation` (`web_evidence`), `Evidence` | `WebSearchCollector` + `WebFetcher` | `WebEvidenceNormalizer` | **P1** | — | NEW | proveedor sin decidir: `VERIFICATION_REQUIRED` |
| Google Business Profile | `local.listing`, `local.performance`, `local.reviews` | location (con acceso de gestión) | ficha; series diarias (`WEBSITE_CLICKS`, `CALL_CLICKS`…); impresiones por keyword mensuales; reviews | location × día o mes | JSON | `Listing`, `Observation` (`listing_observation`, `search_reported`) | `GbpCollector` | `GbpNormalizer` | **P1** | — | NEW | Performance API `VERIFIED_DOCS`; resto `VERIFICATION_REQUIRED` |
| Uberall | `local.listing`, `local.sync_status`, `local.reviews`, `local.performance` | cuenta, locations | locations, listings por directorio, data points (reviews), insights | location × directorio × fecha | JSON | `Listing`, `Observation` | `UberallCollector` | `UberallNormalizer` | **P1** | — | NEW | auth, entornos y `/api/locations` `VERIFIED_DOCS`; resto `VERIFICATION_REQUIRED` |
| GEO Gauntlet (manual) | `ai.answer` | prompt set + motor | run log CSV | prompt × motor × fecha | CSV | `AIVisibilityObservation` | import | `GeoRunLogNormalizer` | P2 | `geo-visibility-toolkit/scripts/analyze_geo.py`, `config/prompts.yaml` | ADAPTER (normalizer del run log); REUSE esquema de prompts | `VERIFIED_LOCAL` |
| Registro de inteligencia de mercado | `ai.answer` | CSV de registro | filas por consulta y motor | consulta × motor × fecha | CSV | `AIVisibilityObservation` | import | `MarketLogNormalizer` | P2 | `inteligencia-mercado-busqueda-generativa/plantillas/registro_medicion.csv` | ADAPTER | `VERIFIED_LOCAL` |
| AI/LLM providers | `ai.answer` | prompt, modelo, parámetros | respuesta (+ citas si el producto las da) | prompt × modelo × repetición | JSON | `AIVisibilityObservation` + `LLMCall` | posterior (Fase 5) | posterior | P2 (LLM fuera de alcance hasta la Fase 5) | `ai-seo-toolkit/scripts/lib/common.get_openai_client` | DO NOT IMPORT | — |

## 2. Search intelligence

| Concepto | Qué es | Fuente | Modelo | ¿Entidad? | Priority | Verification |
|---|---|---|---|---|---|---|
| Search Query | texto normalizado + idioma; etiquetas de intención con provenance | GSC, manual, DataForSEO ideas, prompt sets | `SearchQuery` | sí (id determinista) | P1 | diseño |
| Query Set | conjunto versionado con propósito y contextos | manual o derivado (GSC) | `QuerySet` | sí (revisiones) | P1 | diseño |
| SERP | instantánea query × contexto × momento | DataForSEO SERP | `SERP` | sí | P1 | campos `VERIFIED_DOCS` |
| SERP Result | item con tipo, rank_absolute, rank_group, url, dominio, snippet, anidamiento | DataForSEO SERP | `SERPResult` | sí (id `serp_id#idx`) | P1 | campos orgánicos `VERIFIED_DOCS`; anidados `VERIFICATION_REQUIRED` |
| SERP Feature | tipo canónico de item + observaciones de presencia y propiedad | derivado de `SERPResult` | catálogo `serp_features.yaml` + `Observation` | **no** | P1 | tipos `VERIFIED_DOCS` |
| Observed Competitor | dominio o entidad señalado para revisión en un query set (sin umbrales productivos, ADR-031) | derivado de SERPs | `CompetitorCandidate` + `Observation` | sí (candidato con revisiones) | P1 | diseño |
| Declared Competitor | competidor afirmado por el cliente | humano o config | `DeclaredCompetitor` | sí (revisiones) | P1 | diseño |
