# Search Intelligence (Fase 1A, diseño)

> Estado: **diseño aprobado** (ADR-030), nada implementado. Término preferido: `SERPResult`. Etiquetas de verificación:
> `VERIFIED_DOCS` (comprobado en la documentación oficial durante la Fase 1A, con fuente),
> `VERIFIED_LOCAL` (visto en código o datos locales), `VERIFICATION_REQUIRED` (no verificado: no usar como hecho).

```text
SEARCH QUERY → SERP COLLECTION → SERP → SERP RESULTS → SERP FEATURES → OBSERVED DOMAINS / ENTITIES → COMPETITIVE ANALYSIS
```

## 1. Tres visiones de "búsqueda" que no se deben mezclar

| Visión | Fuente | Qué es | Qué NO es |
|---|---|---|---|
| **Rendimiento propio** | GSC Search Analytics | lo que Google informa de *tu* sitio: clics, impresiones, CTR y **posición media** ponderada por impresiones, agregada por día, país y dispositivo | una SERP; no dice quién más aparece |
| **SERP observada** | DataForSEO SERP API (u otro proveedor) | una instantánea de una SERP, desde un punto de vista (motor, dominio, ubicación, idioma, dispositivo) en un momento | "el ranking" universal: está personalizada, es volátil y es una sola muestra |
| **Estimación de mercado** | DataForSEO Labs, volumen de Google Ads | modelos o bases de datos del proveedor (ranked keywords, tráfico estimado, volumen agregado) | una observación directa: es `third_party_estimate` |

La posición GSC 4,3 y el rank 4 en una SERP observada no son el mismo dato y nunca se
promedian ni se comparan sin declararlo (`measurement_kind` distinto).

## 2. SearchQuery

La identidad de una query es **el texto normalizado + el idioma**. El contexto de la
búsqueda (país, ubicación, dispositivo, motor) pertenece a la **petición de SERP**, no a la
query: la misma query se observa en muchos contextos.

| Campo | Notas |
|---|---|
| `id` | determinista: hash de `normalized_text + language` |
| `text` | tal cual se introdujo |
| `normalized_text` | minúsculas, espacios colapsados, Unicode NFC (sin quitar tildes: en español cambian el significado) |
| `language` | ISO 639-1 |
| `intent_labels[]` | **anotaciones con provenance**, no un campo plano: `{label, source: human \| rule \| third_party (DataForSEO search_intent) \| llm, confidence, method}`. Varias etiquetas pueden convivir y discrepar |
| `origin` | cómo entró: `gsc`, `manual`, `dataforseo_ideas`, `geo_prompt_set`… |
| `metadata` | |

## 3. QuerySet

Conjunto **versionado** de queries con un propósito. Todo análisis competitivo es relativo
a un query set: sin él, "competidor" no tiene sentido.

| Campo | Notas |
|---|---|
| `id`, `revision` | cada cambio de miembros o de parámetros = nueva revisión; las colecciones fijan `query_set_id@revision` |
| `name`, `purpose` | `tracking`, `discovery`, `competitor_benchmark`, `geo_prompts`… |
| `members[]` | `{query_id, weight?, tags[], cluster?, target_url?}` |
| `contexts[]` | combinaciones a observar: `{search_engine, se_domain, country, location (código o nombre del proveedor + coordenadas opcionales), language, device, os?}` |
| `build_provenance` | cómo se construyó (p. ej. "top 200 queries GSC con más de 50 impresiones en los últimos 90 días + 30 manuales") |

Reutilización: la estructura de `geo-visibility-toolkit/config/prompts.yaml` (`id`, `wave`,
`tier`, `geo_axis`, `lang`, `persona`, `intent`, `text`, `target_url`) sirve como plantilla
de miembros de un query set de prompts (`VERIFIED_LOCAL`).

## 4. SERP (instantánea normalizada)

Una SERP = una respuesta para **una query en un contexto y un momento**.

| Campo | Origen DataForSEO (`VERIFIED_DOCS`: SERP Google Organic Live Advanced) | Notas |
|---|---|---|
| `id` | determinista desde el raw | |
| `query_id`, `query_set_id@rev` | | |
| `collection_id`, `raw_artifact_id` | | |
| `search_engine` | endpoint (`google`, …) | |
| `se_domain` | `se_domain` | p. ej. `google.es` |
| `location` | `location_code` / `location_name` / `location_coordinate` | guardar lo pedido **y** lo devuelto |
| `language` | `language_code` | |
| `device`, `os` | `device` (`desktop` \| `mobile`), `os` | |
| `observed_at` | `datetime` (UTC) | cuándo se obtuvo la SERP; distinto de `requested_at` |
| `depth_requested`, `pages_count`, `items_count` | `depth` (máx. 200), `pages_count`, `items_count` | cobertura: si `items_count < depth`, la SERP está completa hasta donde llegó |
| `se_results_count` | `se_results_count` | "resultados aproximados" de Google, solo informativo |
| `item_types[]` | `item_types` | qué tipos aparecieron |
| `spell` | `spell` | autocorrección de Google: **crítico**, puede que la SERP no sea de la query pedida |
| `refinement_chips` | `refinement_chips` | |
| `check_url` | `check_url` | reproducir manualmente |
| `ai_overview_status` | presencia de item `ai_overview` (con `load_async_ai_overview`, coste extra) | `not_requested` \| `absent` \| `present`: sin pedirlo no se puede afirmar ausencia |
| `availability` | | §6.3 de `COLLECTOR_ARCHITECTURE.md` |

## 5. SERPResult (resultado)

| Campo | Origen DataForSEO (`VERIFIED_DOCS`) | Notas |
|---|---|---|
| `id` | `serp_id#<índice en items>` | determinista |
| `serp_id` | | |
| `item_type_raw` | `type` | valor del proveedor tal cual |
| `feature_type` | mapeo al catálogo canónico (§6) | |
| `rank_absolute` | `rank_absolute` | posición entre **todos** los elementos |
| `rank_group` | `rank_group` | posición entre elementos del **mismo tipo** (p. ej. orgánico nº 3) |
| `page` | `page` | |
| `url`, `domain` | `url`, `domain` | `domain` = host devuelto |
| `registrable_domain` | derivado (eTLD+1) | necesita la Public Suffix List. Decisión D-3: dependencia `tldextract` o lista vendorizada |
| `title`, `snippet` | `title`, `description` (+ `pre_snippet`, `extended_snippet`) | |
| `breadcrumb`, `website_name` | `breadcrumb`, `website_name` | |
| `flags` | `checks` (`is_featured_snippet`, `is_image`, `is_video`, `amp_version`, …) | |
| `rich` | `rating`, `price`, `links` (sitelinks), `images` | como JSON, sin modelar a fondo en 1B |
| `parent_item_id` | — | elementos anidados: entradas de un `local_pack`, preguntas de `people_also_ask`, referencias de `ai_overview`, items de `top_stories`. `VERIFICATION_REQUIRED`: la estructura anidada exacta de cada tipo |
| `external_ids` | según el tipo: `cid`/`place_id` (local), id de knowledge graph | `VERIFICATION_REQUIRED` por tipo |
| `raw_locator` | ruta JSON dentro del raw | trazabilidad hasta el byte |
| `pixel_rect` | `rectangle` (con `calculate_rectangles`, coste extra) | opcional |

**Varios resultados del mismo dominio:** se conservan todos los items. Los derivados
calculan por dominio: mejor rank, número de items, items en el top N y features
poseídas. Nunca se deduplica en la normalización.

## 6. SERP features

`SERPFeature` **no es una entidad**. Es:

1. **un catálogo canónico** (`catalog/serp_features.yaml`, propuesta) que mapea los tipos de
   cada proveedor a tipos estables: `organic`, `paid`, `featured_snippet`, `people_also_ask`,
   `local_pack`, `map`, `knowledge_graph`, `images`, `video`, `short_videos`, `top_stories`,
   `shopping`/`popular_products`, `ai_overview`, `discussions_and_forums`, `related_searches`,
   `people_also_search`, `answer_box`, `carousel`, `jobs`, `events`, `hotels_pack`, `other`.
   La lista de tipos de DataForSEO está verificada (`VERIFIED_DOCS`, ver fuentes);
2. **observaciones derivadas** por `(serp, feature_type)`:
   - `serp.feature_present` (bool);
   - `serp.feature_owner_domains` (dominios con items dentro de la feature);
   - `serp.feature_position` (rank_absolute del bloque).

Permite estudiar qué features aparecen, en qué queries, qué dominios aparecen en ellas,
cuáles tiene el cliente, cuáles otros dominios, y las oportunidades (feature presente en
queries del set donde el cliente rankea orgánicamente pero no posee la feature).

**Precaución:** algunos tipos solo se detectan si se pidieron (AI Overview asíncrono, PAA
expandido con `people_also_ask_click_depth`). Si no se pidió, la feature es `not_available`, no `absent`.

## 7. DataForSEO como fuente de Search Market Intelligence

Todas las capabilities necesitan credenciales de pago. **No se conecta en la Fase 1A.**
Precios concretos: `VERIFICATION_REQUIRED` (la documentación indica el modelo de cobro,
pero los importes cambian; consultar la página de precios antes de la Fase 1B).

| Capability | Endpoint | Input | Output | Granularidad | Coste / límites | Canonical | Collector | Normalizer | Verificación |
|---|---|---|---|---|---|---|---|---|---|
| SERP orgánica + features (Google) | `/v3/serp/google/organic/live/advanced/` (también `task_post`/`task_get`) | `keyword` (≤700 car.), `location_*`, `language_*`, `device`, `os`, `depth` (≤200), `se_domain` | `items[]` con `type`, `rank_*`, `url`, `domain`, `title`, `description`… | query × contexto × momento | se cobra "por SERP de hasta 10 resultados"; `depth > 10` cuesta más; operadores ×5; AI Overview y rectangles con suplemento; 2.000 llamadas/min; live = 1 tarea por llamada | `SERP`, `SERPResult` | `DataForSeoSerpCollector` | `DataForSeoSerpNormalizer` | `VERIFIED_DOCS` |
| SERP local (Maps / local finder) | `/v3/serp/google/maps/…`, `/local_finder/…` | query + ubicación (coordenadas) | fichas locales | query × ubicación | `VERIFICATION_REQUIRED` | `SERP`, `SERPResult` (local) | idem | idem | `VERIFICATION_REQUIRED` |
| Otros motores (Bing, YouTube…) | `/v3/serp/{bing,…}/…` | idem | idem | idem | `VERIFICATION_REQUIRED` | `SERP` | idem | por motor | `VERIFICATION_REQUIRED` |
| Volumen de búsqueda (Google Ads) | `/v3/keywords_data/google_ads/search_volume/live/` | ≤1.000 keywords, ubicación, idioma, `date_from`/`date_to` (hasta 4 años), `search_partners` | `search_volume`, `monthly_searches[]`, `competition`, `competition_index`, `cpc`, pujas | keyword × ubicación × mes | 12 peticiones/min por cuenta; Google agrupa volúmenes de variantes similares | `Observation` (`search.demand`, `third_party_estimate`) | `DataForSeoKeywordsCollector` | idem | `VERIFIED_DOCS` |
| Intención de búsqueda | `/v3/dataforseo_labs/google/search_intent/live/` | keywords | etiqueta de intención (modelo del proveedor) | keyword | 2.000 llamadas/min (Labs) | anotación de `SearchQuery.intent_labels` (`source = third_party`) | Labs collector | idem | endpoint `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| Keywords por dominio | `/v3/dataforseo_labs/google/ranked_keywords/live/` | dominio, ubicación, idioma | keywords con posición y volumen **según la base de datos del proveedor** | dominio × keyword | Labs: "in-house databases", solo live | `Observation` (`third_party_estimate`) | Labs collector | idem | endpoint `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| Competidores por SERP (proveedor) | `/v3/dataforseo_labs/google/serp_competitors/live/`, `competitors_domain`, `domain_intersection`, `page_intersection` | keywords o dominios | dominios competidores o intersecciones **calculados por el proveedor** | dominio | Labs | solo **contraste** con nuestros candidatos observados; nunca fuente de verdad (ver `COMPETITOR_MODEL.md`) | Labs collector | idem | endpoint `VERIFIED_DOCS`; campos y método `VERIFICATION_REQUIRED` |
| Tráfico estimado | `/v3/dataforseo_labs/google/bulk_traffic_estimation/live/` | dominios o URLs | tráfico estimado | dominio o página | Labs | `Observation` (`third_party_estimate`) | Labs collector | idem | endpoint `VERIFIED_DOCS`; modelo `VERIFICATION_REQUIRED` |
| SERPs históricas | `/v3/dataforseo_labs/google/historical_serps/live/` | keyword | SERPs pasadas de la base del proveedor | keyword × fecha | Labs | `SERP` con `measurement_kind = third_party_estimate` o de archivo | Labs collector | reutiliza el normalizer SERP si el formato coincide (`VERIFICATION_REQUIRED`) | endpoint `VERIFIED_DOCS` |
| Datos de negocio / reviews | `/v3/business_data/google/my_business_info/…`, `/google/reviews/…`, `/trustpilot/…`, `/tripadvisor/…`, `/business_listings/search/live/` | nombre, ubicación o id | ficha, reviews | negocio | task o live según el endpoint | `Listing`, `Observation` (reviews) | Business Data collector | idem | endpoints `VERIFIED_DOCS`; campos `VERIFICATION_REQUIRED` |
| IA: respuestas de LLM | AI Optimization API: *LLM Responses* (ChatGPT, Claude, Gemini, Perplexity) y *LLM Scraper* (ChatGPT, Gemini) | prompt | respuesta estructurada (API) o respuesta raspada de la interfaz | prompt × motor × momento | live y standard | `AIVisibilityObservation` | AI collector (Fase posterior) | idem | existencia `VERIFIED_DOCS`; si incluye citas y sus campos: `VERIFICATION_REQUIRED` |
| IA: menciones | AI Optimization API: *LLM Mentions* (`search_mentions`, `top_mentioned_domains`…) | keyword, marca o dominio | agregados de menciones de la base del proveedor | agregado | solo live | `Observation` (`third_party_estimate`) | idem | idem | `VERIFIED_DOCS` (según la documentación, no devuelve citas individuales) |

**Distinción importante en IA:** una respuesta obtenida vía **API** de un LLM (LLM Responses)
no es lo que ve un usuario en la **interfaz** (LLM Scraper o el GEO Gauntlet manual). Son dos
fuentes de observación distintas y se registran con `source_id` y `mode` diferentes.

## 8. Métricas competitivas derivables de SERPs (sin "SEO score")

Todas son `Observation`s calculadas por analyzers, parametrizadas y trazables a `SERPResult`s:

| Métrica | Definición | Parámetros |
|---|---|---|
| presencia de dominio | nº (y %) de queries del set con ≥1 item del dominio en el top N | N, tipos de item contados |
| distribución de posiciones | histograma del mejor `rank_group` orgánico por query | buckets |
| frecuencia de dominio | apariciones totales (todos los items) / nº de SERPs | |
| overlap | Jaccard entre los conjuntos de queries donde aparecen cliente y dominio X (top N) | N |
| query gap | queries del set donde X está en el top N y el cliente no está (o está por debajo de M) | N, M |
| propiedad de features | por feature: queries donde la feature aparece y quién la posee | feature types |
| visibilidad ponderada | Σ w(rank) por query, con **curva de pesos declarada** (p. ej. CTR por posición) | la curva es un **supuesto del modelo**, se versiona y se muestra; no hay curva por defecto oculta |
| intent gap | queries de una intención (etiqueta con provenance) donde el cliente no aparece | fuente de la etiqueta |
| content gap | requiere contenido de las páginas competidoras (crawler o web fetch): **no** sale solo de la SERP | fuente de contenido |

Reglas: cada métrica declara su denominador, excluye (y cuenta) las SERPs `not_available`,
y registra la versión del query set y de las collections.

## 9. Tests de contrato específicos de SERP (diseño)

| # | Test |
|---|---|
| S-01 | misma query en `desktop` y `mobile` → dos SERPs distintas; el `SearchQuery.id` no cambia |
| S-02 | distinta `location` (código y coordenadas) → SERPs distintas; se guardan la ubicación pedida y la devuelta |
| S-03 | distinto `language` → SERPs distintas; el idioma es parte del id de la query, no de la SERP |
| S-04 | distinto motor o `se_domain` → SERPs distintas; el catálogo de features mapea tipos por motor |
| S-05 | fixture con `featured_snippet`, `people_also_ask`, `local_pack`, `ai_overview`, `top_stories` → `feature_type` canónico correcto; los items anidados apuntan a su `parent_item_id` |
| S-06 | tipo desconocido del proveedor → `feature_type = other` + `item_type_raw` conservado; no falla |
| S-07 | dos items orgánicos del mismo dominio → ambos se conservan; el derivado "mejor rank por dominio" toma el menor `rank_group` |
| S-08 | `spell` presente → la SERP se marca con autocorrección y la regla no la trata como SERP de la query original sin declararlo |
| S-09 | `items_count < depth` → cobertura completa hasta el final; `depth` alcanzado → ausencia fuera del top `depth` = `not_available` |
| S-10 | AI Overview no pedido → `ai_overview_status = not_requested`; ningún finding de "no aparece en AI Overview" |
| S-11 | detección de competidor observado: un dominio en 1 de 100 SERPs nunca es candidato; con parámetros experimentales explícitos, un dominio recurrente pasa a candidato para revisión (sin umbrales productivos por defecto, ADR-031) |
| S-12 | declarado frente a observado: un competidor declarado ausente en todas las SERPs completas → observación "declared_not_observed"; con SERPs `partial` → `not_available` |
| S-13 | `response_hash` ignora campos volátiles (`id`, `time`, `cost`) → dos raws idénticos salvo esos campos = duplicado |

## Fuentes consultadas

- DataForSEO SERP Google Organic Live Advanced: https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/
- DataForSEO Labs overview: https://docs.dataforseo.com/v3/dataforseo_labs/overview/
- DataForSEO Keywords Data (Google Ads search volume): https://docs.dataforseo.com/v3/keywords_data/google_ads/search_volume/live/
- DataForSEO Business Data overview: https://docs.dataforseo.com/v3/business_data/overview/
- DataForSEO AI Optimization overview: https://docs.dataforseo.com/v3/ai_optimization/overview/
