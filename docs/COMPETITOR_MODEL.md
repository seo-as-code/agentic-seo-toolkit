# Modelo de competidores (Fase 1A, diseño)

> Estado: **diseño aprobado** (ADR-031), nada implementado. No hay clasificación automática ni umbrales productivos.

## 1. Dos conceptos distintos

| | **Declared Competitor** | **Observed Search Competitor** |
|---|---|---|
| Origen | lo declara el cliente o el proyecto (brief, config, reunión) | surge de datos: aparece repetidamente en las SERPs de un query set |
| Naturaleza | afirmación humana | observación calculada |
| Alcance | el negocio (mercado, producto) | un query set concreto, en contextos concretos y un periodo |
| Puede no coincidir | un competidor de negocio puede no competir en búsqueda | un participante de la SERP puede no ser competidor de negocio (marketplace, directorio, medio) |

Nunca se funden en un único campo. Su **cruce** es información valiosa (§6).

## 2. Modelos propuestos

### `DeclaredCompetitor` (entidad, con revisiones)
| Campo | Notas |
|---|---|
| `id`, `revision`, `project_id` | |
| `name` | nombre comercial |
| `domains[]` | uno o varios (marca multidominio, ccTLDs) |
| `entity_id?` | enlace a `Entity` si existe |
| `declared_by`, `declared_at`, `declaration_source` | quién lo declaró y dónde (brief, config) |
| `claimed_relationship` | lo que dice el cliente (`direct`, `indirect`, …): es **una afirmación**, no una clasificación verificada |
| `scope` | mercados, líneas de negocio o query sets a los que aplica |
| `status` | `active` \| `retired` (nueva revisión) |

### `CompetitorCandidate` (entidad, con revisiones)
Un dominio o entidad **señalado para revisión** a partir de observaciones en un query set y una ventana de collections. **No hay umbrales productivos** (ADR-031): los parámetros de detección son experimentales y sin valores por defecto, y se validarán con experimentos, gold sets, revisión humana y evidencia suficiente.
| Campo | Notas |
|---|---|
| `id`, `revision`, `project_id` | |
| `subject` | `registrable_domain` (y opcionalmente `entity_id`) |
| `query_set_id@rev`, `collection_ids[]`, `run_id` | contexto exacto de la observación |
| `observation_ids[]` | las `Observation`s que lo justifican (presencia, overlap, posiciones…) |
| `detection_rule_id`, `detection_rule_version`, `params` | regla determinista y parámetros **experimentales** (config explícita del experimento; sin valores por defecto productivos) |
| `status` | `candidate` → `confirmed` \| `rejected` \| `needs_review` (por humano, con motivo) |
| `classification` | **opcional y con provenance**: `{label, assigned_by: human \| rule, evidence_ids[], rationale}`. Nunca automática en 1B |
| `matches_declared_competitor_id?` | si coincide con un competidor declarado |

### `CompetitorObservation` → **no es un modelo nuevo**
Son `Observation`s (ver `COLLECTOR_ARCHITECTURE.md` §8.3) con `subject.kind = domain` y
propiedades del catálogo: `serp.domain_presence_rate`, `serp.domain_best_rank_distribution`,
`serp.query_overlap_jaccard`, `serp.feature_ownership`, etc.

## 3. De query set a candidato

```text
QUERY SET (versión fijada) + contextos
    ↓ collections de SERP (complete/partial registrado)
SERPs → SERPResults
    ↓ analyzer: agrupa por registrable_domain
DOMAIN OBSERVATIONS (presencia, frecuencia, overlap, posiciones, features, intenciones)
    ↓ regla determinista con parámetros experimentales (sin umbrales productivos)
COMPETITOR CANDIDATE (status = candidate)
    ↓ revisión humana (o regla futura con evidencia)
confirmed / rejected (+ clasificación con provenance)
```

**Salvaguardas:**
- Un dominio que aparece una vez **nunca** es candidato ni competidor.
- **Señales que se recogen desde el inicio**, siempre, sin juzgar:
  - `appearance_count` (apariciones totales);
  - `query_count` (queries distintas del set donde aparece);
  - overlap con el cliente;
  - posiciones (mejor rank y distribución);
  - intención de las queries (etiquetas con fuente);
  - features que posee;
  - dominio (registrable);
  - entidad (si está enlazada).
- **No se fijan umbrales productivos** (p. ej. "≥ X % de queries y ≥ K queries"). Cualquier umbral es un parámetro de experimento, declarado explícitamente y registrado en provenance. Se validará con experimentos, gold sets, revisión humana y evidencia suficiente antes de usarlo en producción.
- El denominador son solo las SERPs `complete`. Las `partial` y `failed` se cuentan aparte.
- El propio dominio del cliente (y sus dominios declarados) se excluye y se etiqueta `self`.
- Los resultados se reportan **por contexto** (dispositivo, ubicación): un dominio puede
  competir en móvil en Madrid y no en escritorio en Barcelona.

## 4. Señales disponibles (para reglas futuras; ninguna clasifica sola)

| Señal | Fuente | Tipo |
|---|---|---|
| frecuencia de aparición | SERPResults | `serp_observation` |
| overlap de queries con el cliente | SERPResults | `serp_observation` |
| posición (mejor rank, distribución) | SERPResults | `serp_observation` |
| intención de las queries donde aparece | `SearchQuery.intent_labels` (con fuente) | depende de la etiqueta |
| features que posee | SERPResults (tipo + dominio) | `serp_observation` |
| categoría del dominio | DataForSEO Labs `categories_for_domain` (`VERIFICATION_REQUIRED` campos) o humano | `third_party_estimate` / humano |
| entidad | `Entity` + evidencia web | `web_evidence` |
| relación con el negocio | humano (brief) | afirmación |
| tipo de dominio (marketplace, directorio…) | humano, o regla futura con evidencia (páginas del dominio, schema) | con provenance |
| competidores según el proveedor | DataForSEO Labs `serp_competitors` / `competitors_domain` | `third_party_estimate`: **solo para contrastar** |

## 5. Clasificaciones (vocabulario, no algoritmo)

`direct_competitor`, `indirect_competitor`, `marketplace`, `aggregator`, `directory`,
`informational_source` (medios, wikis, blogs), `other_serp_participant`, `self`, `unknown`.

- Se asignan solo con `assigned_by` y evidencia.
- En Fase 1B no hay regla automática. Si más adelante se añade una, será un
  `Finding`/propuesta revisable, nunca un valor impuesto.
- Un dominio puede tener una clasificación distinta por query set (una marca de medios es
  `informational_source` en queries informativas y `direct_competitor` en otras).

## 6. Cruce declarado frente a observado

| Caso | Observación resultante | Condición |
|---|---|---|
| declarado y observado | `competitor.declared_and_observed` | aparece en SERPs `complete` del set (se registran las señales, sin umbral productivo) |
| declarado y no observado | `competitor.declared_not_observed` | 0 apariciones en top N con cobertura `complete`. Con `partial` → `not_available` |
| observado y no declarado | `competitor.observed_not_declared` | aparece de forma recurrente según los parámetros experimentales declarados; pasa a revisión humana |

Son **observaciones**. Un finding solo surge de una regla del catálogo (p. ej.
`COMP.UNDECLARED_SEARCH_COMPETITOR`), y siempre con su evidencia.

## 7. Análisis competitivo posterior (métricas)

Query gap, overlap, visibilidad (con curva declarada), distribución de posiciones,
propiedad de features, frecuencia de dominio, presencia, content gap (necesita el
contenido de los competidores: crawl o web fetch) e intent gap (necesita etiquetas de
intención con fuente). Definiciones en `SEARCH_INTELLIGENCE.md` §8.
**Sin "SEO score" agregado.**

## 8. Tests de contrato (diseño)

| # | Test |
|---|---|
| C-01 | dominio en 1 SERP de 100 → no es candidato |
| C-02 | con parámetros experimentales explícitos, un dominio recurrente → candidato con `observation_ids`, `detection_rule_id` y `params` registrados; sin parámetros → no se generan candidatos (no hay valores por defecto) |
| C-03 | el dominio propio del cliente nunca es candidato (`self`) |
| C-04 | subdominios (`blog.x.com`, `www.x.com`) agregan a `x.com` por registrable domain; `x.co.uk` se resuelve bien (PSL) |
| C-05 | declarado sin apariciones con SERPs completas → `declared_not_observed`; con SERPs parciales → `not_available` |
| C-06 | la clasificación sin `assigned_by` o sin evidencia se rechaza |
| C-07 | los parámetros experimentales se leen de una config explícita; cambiarlos cambia el resultado y queda registrado en provenance |
| C-08 | resultados separados por contexto (dispositivo y ubicación) |
| C-09 | los competidores del proveedor (Labs) se guardan como `third_party_estimate` y no crean candidatos por sí solos |
