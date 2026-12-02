# Inventario de reutilización

> **Nota de nomenclatura (diciembre de 2026):** «GEO Gauntlet» se publicó como [ai-visibility-benchmark](https://github.com/seo-as-code/ai-visibility-benchmark) y «AI Search Diagnostic Lab» como [glassbox-ai-search](https://github.com/seo-as-code/glassbox-ai-search). Este documento conserva los nombres originales porque es un registro histórico.

Inventario de **solo lectura** hecho en la Fase 0. Ningún proyecto existente se ha modificado.
Estrategia: `capacidad existente → adapter → contrato interno` (ADR-001).
Siguiendo las reglas de confidencialidad establecidas en `docs/DATA_GOVERNANCE.md`, los
scripts específicos de un cliente se describen de forma genérica.

Estado: **P** = en producción/uso real · **E** = exploratorio/demo · **C** = específico de un cliente (reutilizar la lógica, no el script).
Es una valoración preliminar hecha leyendo el código, sin ejecutarlo. Hay que confirmarla en la Fase 1 antes de escribir cada adapter.

## SEO-as-Code-Toolkit (`parent-workspace/`, raíz)

| Capacidad | Ubicación | Qué hace | Estado | Contrato destino | Adapter previsto |
|---|---|---|---|---|---|
| Extracción GSC | `scripts/gsc/gsc_fetch.py` | Search Analytics API, dimensiones `page, query`, paginado, CSV | P | `Source` + `SearchPerformance` | `GscCollector` (llama a la función existente) + normalizer de su CSV |
| OAuth GSC | `scripts/gsc/gsc_oauth.py` | flujo OAuth, token local | P | — (credenciales fuera de modelos) | reutilizar tal cual desde el collector |
| Análisis GSC | `scripts/gsc/gsc_analyze_enterprise.py`, `analisis_gsc*.py` | agregados y Excel por periodo | P | `Metric` | extraer los cálculos a `analyzers/`; el Excel pasa a ser un `Reporter` |
| Envío de sitemap | `scripts/gsc/enviar_sitemap.py` | submit de sitemap vía API | P | `ToolSpec` (efecto lateral) | herramienta futura para agentes (`side_effects=True`) |
| Extracción GA4 | `scripts/ga4/ga4_extract.py`, `ga4_oauth.py` | Data API, OAuth | P | `Source` + `AnalyticsData` | `Ga4Collector` + normalizer |
| Análisis GA4 | `scripts/ga4/ga4_analyze*.py` | canales, landing pages, tendencia diaria | P | `Metric` | analyzers; `normalize_channel` como utilidad del normalizer |
| CrUX | `scripts/crux/crux_analyze_enterprise.py` | consulta la CrUX API, p75 y estado pass/fail | P | `Source` + `Metric` (`lcp_p75`, …) | `CruxCollector`; `pass_status` pasa a ser una regla (`PERF.LCP_POOR`) |
| Screaming Frog | `scripts/sf/sf_utils.py`, `leer_sf.py`, `limpiar_sf.py` | carga CSV de SF, columnas por tiers, filtrado HTML | P | `Source` + `CrawlResource`/`HtmlDocument` (ADR-036) | normalizer de exportaciones de SF sobre `sf_utils.load_sf_csv` |
| Top issues SF | `scripts/sf/top_issues_*.py` | prioriza issues on-page | C | `Finding` | reescribir como reglas del catálogo, sin nombres de cliente |
| Config de sitio | `scripts/lib/site_config.py` | carga `config/site.local.yaml` (`gsc_site_url`, `origin`, `sitemap_url`) | P | `settings.sources.gsc.property`, `project.domain` | patrón `*.local.yaml` reutilizado como `config/<proyecto>.yaml` git-ignored |
| Orquestador | `maestro_seo.py`, `scripts/maestro_analisis_enterprise.py` | ejecuta los módulos en secuencia | P | `workflows/` (futuro) | referencia para el primer workflow determinista |

## AI-SEO-Toolkit (`ai-seo-toolkit/`)

| Capacidad | Ubicación | Estado | Contrato destino | Nota |
|---|---|---|---|---|
| Mapa semántico | `scripts/modules/01_semantic_map.py` | E | `Entity`, `Metric` | candidato a analyzer |
| Extracción de entidades | `scripts/modules/02_entity_extraction.py` | E | `Entity` + `Evidence` | si usa LLM → `Interpreter` con `LLMCall`; la evidencia sigue viniendo del texto fuente |
| Clasificador de intención | `scripts/modules/03_intent_classifier.py` | E | `Metric` / atributo de query | decidir si es regla o LLM (ADR-006) |
| Tono/estilo, reescritura IA | `04_tone_style.py`, `06_ai_rewrite.py` | E | fuera de alcance (generación) | no es auditoría; evaluar en la Fase 6 |
| Gaps de contenido, competidores | `05_content_gaps.py`, `09_competitor_gap.py` | E | `Finding` (`content`) | reglas + evidencia |
| Auditoría técnica | `07_technical_audit.py` | E | `Finding` (`technical_seo`) | solapa con Screaming Frog: unificar |
| UX/CRO | `08_ux_cro.py` | E | fuera de alcance inicial | — |
| Plan de acción, informe ejecutivo | `10_action_plan.py`, `11_executive_report.py` | E | `Recommendation`, `Reporter` | usar como plantilla del reporter ejecutivo |
| Estrategia de blog | `12_blog_strategy.py`, `lib/blog_strategy_utils.py` | E | fuera de alcance inicial | — |
| Orquestador | `scripts/orchestrator/ai_seo_master.py` | E | `workflows/` | referencia |
| Prompts | `prompts/` | E | versionado de prompts para `LLMCall.prompt_id/version` | inventariar en la Fase 5 |

## programmatic-SEO (`programmatic-seo/`)

| Capacidad | Ubicación | Estado | Contrato destino | Nota |
|---|---|---|---|---|
| Planner basado en reglas | `scripts/planner/pseo_planner.py`, `lib/pattern_rules.py` | E | `Rule` → `Finding` (oportunidades) | ya está basado en reglas deterministas desde GSC + crawl: encaja con `rules/` |
| Specs de páginas | `templates/*.spec.yaml.example` | E | `Recommendation` (tipo "crear página") | Fase 6 |
| Orquestador | `scripts/orchestrator/pseo_master.py` | E | `workflows/` | referencia |

## GEO Visibility Toolkit (`geo-visibility-toolkit/`, antes geo-ai-visibility-case-study)

| Capacidad | Ubicación | Estado | Contrato destino | Nota |
|---|---|---|---|---|
| Protocolo GEO Gauntlet | `config/prompts.yaml`, `scripts/build_gauntlet_all_prompts.py` | P | `AIVisibilityObservation` (`prompt_id`, `prompt_version`, repeticiones) | adapter del run log → observaciones |
| Scoreboard | `scripts/analyze_geo.py` | P | `Metric` (share of voice, tasa de citación) + regla `GEO.ENTITY_NOT_MENTIONED` | analyzer + regla |
| Duplicados de prompts | `scripts/check_prompt_duplicates.py` | P | validación de datasets de prompts | utilidad de la Fase 4 |
| Crawl de inventario de URLs | `scripts/crawl_*.py` | C | `CrawlResource`/`HtmlDocument` (ADR-036) | generalizar; no usar el script del cliente |
| Informes ODS | `scripts/build_*_report_ods.py` | C | `Reporter` | reutilizar el formato, no el contenido |
| Metodología | `geo-audit-case-study/METHODOLOGY*.md` | P | docs de `Experiment` / protocolo | referencia para `evaluation_protocol` |

## Inteligencia de mercado en búsquedas generativas (`inteligencia-mercado-busqueda-generativa/`)

| Capacidad | Ubicación | Estado | Contrato destino | Nota |
|---|---|---|---|---|
| Registro de medición | `plantillas/registro_medicion.csv` (`fecha, consulta_id, texto_consulta, motor, marca_mencionada, url_citada, dominios_citados, dominio_ganador, resultado, notas`) | P | `AIVisibilityObservation` | normalizer directo CSV → observación |
| Plantillas de proyecto/consultas | `plantillas/*.ejemplo.yaml` | P | `Project`, prompts | referencia de config |
| Metodología del estudio | `docs/ESTUDIO_*.md` | P | `Experiment` (diseño observacional) | — |

## AI Search Diagnostic Lab (`ai-search-diagnostic-lab/`)

| Capacidad | Ubicación | Estado | Contrato destino | Nota |
|---|---|---|---|---|
| Modelos de investigación | `src/data/models.py`: `Entity`, `Document`, `Chunk`, `InformationNeed`, `Query`, `RelevanceLabel`, `EvidenceAnnotation` | P (investigación) | adapter futuro ↔ `Entity`, `Evidence` | ADR-008: no importar ni copiar |
| Validación de datasets | `src/data/validation.py` | P | referencia para validar gold sets (Fase 4) | — |
| Vocabulario de evidencia | `EvidenceAnnotation` (polarity, strength, scope) | P | `EvidenceLink.polarity` alineado | ADR-014 |
| Experimentos de recuperación | `experiments/` (vacío), `docs/methodology.md` | E | propiedad del lab (ADR-015) | mismo vocabulario que `Experiment` |

## Solapamientos que hay que resolver antes de implementar (regla de no duplicación)

1. **Auditoría técnica:** `ai-seo-toolkit/07_technical_audit.py` frente a los scripts de Screaming Frog. Hace falta un único normalizer de crawl → `CrawlResource`/`HtmlDocument` (ADR-036).
2. **Crawling:** crawlers específicos en `geo-visibility-toolkit` frente a Screaming Frog. No crear un tercero.
3. **Medición GEO:** GEO Gauntlet frente al registro de inteligencia de mercado. Los dos deben mapearse a `AIVisibilityObservation`.
4. **Entidades:** `ai-seo-toolkit/02_entity_extraction.py`, el `Entity` del lab y el `Entity` de este toolkit.
5. **Orquestadores:** tres "master" scripts distintos. Tomar uno como referencia del primer workflow.
