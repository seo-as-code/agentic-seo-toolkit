---
STATUS: DRAFT
TYPE: PRODUCT_VISION
IMPLEMENTATION: NOT AUTHORIZED (este documento no autoriza implementación)
AUTHORITY: orientación de producto; las especificaciones y los ADRs siguen siendo la autoridad técnica
LAST_REVIEWED: 2026-10-08
---

# Product Vision — Agentic SEO Toolkit

> **Estado: DRAFT.** North Star del proyecto. Orienta las especificaciones futuras; no las sustituye, no
> sustituye ni modifica ningún ADR, no autoriza implementación y no reabre decisiones aceptadas
> (§16 *Relationship with current architecture*).

## 0. Cómo leer este documento

Cada afirmación relevante lleva una etiqueta:

| Etiqueta | Significado |
|---|---|
| **[DECIDED + ADR]** | Decisión ya aceptada, respaldada por un ADR o por una decisión registrada del usuario. Este documento solo la refleja. |
| **[DIRECTION]** | Dirección de producto aceptada conceptualmente, todavía sin especificación técnica. No es una decisión de arquitectura. |
| **[OPEN]** | Decisión pendiente. No debe tratarse como resuelta de forma implícita. |

Una DIRECTION solo se convierte en decisión técnica mediante el ciclo SDD (SPECIFY → VERIFY → DECIDE → AUTHORIZE).
Si este documento y un ADR discrepan, prevalece el ADR.

## 1. Misión

Construir una plataforma profesional de auditoría e inteligencia que convierta un dominio y su contexto de proyecto en
un análisis SEO, GEO y AI Visibility trazable, priorizado y verificable, apoyado en la mejor evidencia disponible.

El objetivo **no** es un crawler ni una herramienta GEO aislada, sino un sistema que relaciona evidencia de varias
fuentes y perspectivas sin perder su procedencia.

## 2. North Star

> Construir una plataforma profesional de auditoría e inteligencia SEO, GEO y AI Visibility que permita introducir un
> dominio/URL, conectar fuentes propias y externas, adquirir y normalizar evidencia, ejecutar análisis deterministas y
> experimentales, medir la visibilidad en buscadores y en sistemas de IA, diagnosticar problemas, estimar el impacto de
> negocio, generar recomendaciones accionables y, progresivamente, ejecutar acciones mediante agentes observables y
> evaluables.

Pregunta de control para cualquier desarrollo futuro: **¿esto acerca el sistema a este producto sin romper la
trazabilidad ni el núcleo determinista?**

## 3. Modelo conceptual: URL/domain + Project Context

**[DIRECTION]** La entrada del producto no es "una URL". Es:

```text
URL / dominio  +  Project Context  →  Audit / Intelligence System
```

Una URL basta para parte del análisis técnico. Otros análisis necesitan contexto que la URL no contiene:

| Contexto | Lo necesitan, por ejemplo |
|---|---|
| marca y entidades | AI Visibility, Local & Entity |
| competidores declarados | Search Intelligence, AI Visibility (ADR-031) |
| mercados, países e idiomas | Search Intelligence, AI Visibility |
| cuentas y credenciales conectadas | Search Performance (GSC, GA4), Local (GBP) |
| conjuntos de keywords o prompts | Search Intelligence, AI Visibility |
| datasets o exports | fuentes `import_export` |

El sistema debe producir, con el contexto disponible, el subconjunto de análisis que ese contexto permite, y declarar
qué no pudo analizar y por qué. Nunca debe presentar como completo un análisis al que le faltan fuentes.

## 4. Flujo del producto

```text
URL/domain + project context
→ adquisición → normalización → evidencia / provenance
→ análisis → métricas / reglas → findings
→ diagnosis ‖ business impact
→ recommendations / action plan
→ report / dashboard / API
→ remeasurement (nuevo Run)
```

Y, progresivamente: agentes observables y evaluables, y ejecución de acciones con validación (§11).

## 5. Principios

| # | Principio | Estado |
|---|---|---|
| A | **Deterministic core first.** Adquisición, normalización, métricas y reglas son deterministas. Los workflows deterministas son el núcleo; la capa agentic se apoya después en ellos y en las capacidades existentes. Los LLM no sustituyen reglas deterministas suficientes. | [DECIDED + ADR] ADR-002, ADR-006 |
| A.1 | **LangGraph no es la arquitectura del dominio.** Los modelos no conocen ningún orquestador y `WorkflowState` es JSON puro; LangGraph será una capa de orquestación / ejecución agentic cuando llegue el momento. | [DECIDED + ADR] ADR-003, ADR-004; AGENTS.md §18 |
| B | **Shared evidence, separate domains.** Los dominios comparten infraestructura de adquisición, normalización, provenance y evidencia, pero mantienen sus propios modelos, métricas, reglas, análisis, findings y diagnósticos. No hay un modelo analítico único. | [DECIDED] separación GSC/GEO (decisión del usuario, 2026-09-30, `ROADMAP.md`); ADR-029 (`Observation` general). Mecanismo de separación: ADR-043 (PROPOSED) |
| C | **Run explícito.** El análisis se ejecuta dentro de un Run, distinto de la adquisición. El Run permite ejecutar análisis, mantener historial, comparar ejecuciones, re-medir y vincular cada resultado a una ejecución concreta. | [DECIDED + ADR] ADR-025, ADR-026. Entradas del Run y ejecutor: ADR-042 (PROPOSED) |
| D | **Métricas y reglas explícitas.** Entre análisis y findings hay una capa explícita de métricas, reglas e interpretación. Un finding nunca es un resultado implícito del análisis. | [DECIDED + ADR] ADR-002, ADR-017 |
| E | **Business Impact como capacidad propia**, en paralelo a Diagnosis (§9). | [DIRECTION] |
| F | **Remeasurement.** `Recommendation → ValidationPlan → nuevo Run → Outcome`. La recomendación no es el final del sistema. | [DECIDED + ADR] ADR-011 (contrato); la capacidad de producto es [DIRECTION] |
| G | **Evaluation antes de LLM críticos.** Ningún componente interpretativo con LLM entra sin un evaluation harness explícito. Usar un LLM no equivale a tener un sistema fiable. | [DECIDED] principio de secuencia de `ROADMAP.md`; ADR-013 (la confianza auto-declarada por un LLM no cuenta) |
| H | **LangSmith, solo transversal.** Podrá usarse para tracing, observabilidad y evaluación; nunca como source of truth. La verdad vive en los modelos del sistema (`LLMCall`, provenance, decisiones registradas). | [DIRECTION]; coherente con ADR-005 (la trazabilidad son modelos, no logs) |
| I | **Provenance obligatoria.** Todo resultado se traza hasta el raw adquirido. | [DECIDED + ADR] ADR-005, ADR-026, ADR-033 |
| J | **Sin dependencia estructural de un proveedor.** Las fuentes entran por catálogo y contrato de collector; ningún proveedor concreto es requisito del núcleo. | [DECIDED + ADR] ADR-027, ADR-040 |

## 6. Dominios del producto

**[DIRECTION]** Cinco dominios principales. Todos usan la infraestructura común (§8) y ninguno comparte modelos de
dominio con otro. Lo que sigue describe su alcance, no su especificación.

### 6.1 Technical & On-page SEO

- **Problema:** si el sitio es rastreable, indexable, renderizable, rápido y comprensible para buscadores y sistemas
  de IA.
- **Evidencia:** lo que el servidor devuelve a un crawler (`crawl_observation`), datos de campo y de laboratorio
  (`field`, `lab`), validación de datos estructurados (`validation`).
- **Fuentes:** crawler nativo [DECIDED + ADR] ADR-035/036; Screaming Frog (aparcada, [DECIDED] decisión del usuario
  2026-09-30); CrUX; PageSpeed / Lighthouse.
- **Análisis:** crawlability, indexability, rendering, contenido, enlazado interno, datos estructurados, rendimiento.

### 6.2 Search Performance

- **Problema:** cómo rinde el sitio en el buscador: impresiones, clics, CTR, queries, landing pages.
- **Evidencia:** métricas que el buscador informa sobre el propio sitio (`search_reported`) y comportamiento medido en
  el sitio (`analytics`).
- **Fuentes:** Google Search Console; GA4 cuando corresponda.
- **Análisis:** rendimiento por query y página, evolución entre Runs, relación entre búsqueda y negocio.
- **Restricción vigente:** [DECIDED + ADR] los catálogos de producción no contienen capabilities ni propiedades
  `search.*`; el slice de búsqueda de la Fase 0 pasa a un dominio de prueba (`fixture.*`) en `tests/`;
  `SearchPerformance` se conserva para el futuro dominio GSC; `SEARCH.CTR_BELOW_EXPECTED` sale del catálogo de
  producción cuando la regla sale de `src` (ADR-040 D-A12, decisión 7, alternativa C; SPEC-PIPE-001 §10; la retirada
  se ejecuta en SPEC-PIPE-002 M3). Este documento no reabre esa decisión.

### 6.3 Search Intelligence

- **Problema:** el entorno de búsqueda en el que compite la entidad, no solo el estado interno del sitio.
- **Alcance:** SERPs, rankings, keywords, search landscape, competidores, SERP features, oportunidades de búsqueda,
  contexto geográfico y lingüístico, e histórico cuando esté disponible.
- **Evidencia:** observaciones de SERP desde un punto de vista concreto (`serp_observation`) y estimaciones de terceros
  (`third_party_estimate`). Son tipos de medición distintos y no se mezclan (COLLECTOR_ARCHITECTURE §7).
- **Modelo ya decidido:** [DECIDED + ADR] `SearchQuery`, `QuerySet`, `SERP`, `SERPResult` y SERP features como tipos
  de catálogo (ADR-030); competidores declarados frente a observados, sin clasificación automática (ADR-031).
- **Análisis:** search landscape, presencia y posiciones frente a competidores, features que capturan la SERP,
  oportunidades y su contexto.

**DataForSEO — proveedor estratégico.** [DIRECTION] DataForSEO es la fuente estratégica y prioritaria de este dominio.
Puede aportar una parte fundamental de la evidencia necesaria para observar resultados de búsqueda, analizar rankings,
estudiar keywords y competidores, estudiar SERP features, construir el search landscape y contextualizar oportunidades
y problemas SEO. Dos matices de rigor:

- DataForSEO entrega tanto observaciones (SERP API → `serp_observation`) como estimaciones (Labs: ranked keywords,
  tráfico estimado, competidores → `third_party_estimate`). El producto debe conservar esa distinción hasta el
  informe.
- DataForSEO es un **proveedor de evidencia dentro del dominio**, no una dependencia arquitectónica del sistema:

```text
Correcto                                  Incorrecto
Search Intelligence                       Agentic SEO Toolkit
├── DataForSEO                            └── DataForSEO
├── otras fuentes de Search Intelligence
└── futuras fuentes
```

Entra como una Source más del catálogo, con sus capabilities y su collector (ADR-027, ADR-040). La incorporación de
fuentes equivalentes o complementarias queda abierta ([OPEN] §14.8).

### 6.4 AI Visibility / GEO

- **Problema:** cómo aparece una marca o entidad en las respuestas de sistemas de IA.
- **Alcance:** menciones de marca y entidades, citas y URLs citadas, visibilidad, share of voice, comparación entre
  modelos y proveedores, observaciones por prompt.
- **Evidencia:** respuestas de un sistema de IA a un prompt (`ai_answer`, COLLECTOR_ARCHITECTURE §7).
- **Fuentes:** proveedores y modelos de IA, conjuntos de prompts versionados.
- **Dirección:** [DIRECTION] las consultas a sistemas de IA son **adquisición**: el proveedor es una Source, cada
  consulta pertenece a una Collection y la respuesta se conserva como RawArtifact (prompt, proveedor, modelo,
  configuración, timestamp, respuesta, citas). Las métricas se calculan después, en el análisis. El muestreo y la
  reproducibilidad forman parte de la metodología del dominio.
- **Abierto:** cómo se implementa la adquisición de cada proveedor (§7.2) y la semántica del LLM como objeto de
  medición (§7.1). La naturaleza de `AIVisibilityObservation` sigue abierta (`ROADMAP.md`).

### 6.5 Local & Entity

- **Problema:** presencia local y coherencia de la información de la entidad.
- **Alcance:** fichas de Google Business Profile, consistencia NAP y de entidad, presencia local, información de
  entidad.
- **Evidencia:** estado de fichas y directorios (`listing_observation`); métricas de rendimiento de la ficha
  (`search_reported`).
- **Fuentes:** GBP, Uberall, otras fuentes locales.

### 6.6 Search Intelligence como contexto del diagnóstico

**[DIRECTION]** El producto no diagnostica SEO observando solo el sitio. Combina perspectivas:

| Perspectiva | Ejemplos de fuentes |
|---|---|
| 1. Sistema propio | crawler, GSC, GA4, CrUX |
| 2. Entorno de búsqueda | DataForSEO, SERPs, keywords, rankings, competidores |
| 3. Entorno de IA | proveedores de IA, prompts, respuestas, citas, visibilidad |
| 4. Entorno local / entidad | GBP, Uberall, datos de entidad |
| 5. Impacto de negocio | métricas observadas y derivadas; estimaciones cuando proceda |

Estas perspectivas se relacionan mediante evidencia y provenance, sin fundirse en un único modelo de dominio. Un
análisis que cruce dominios debe declararse explícitamente como tal; su mecanismo no está especificado.

## 7. Semántica de AI / LLM — cuestiones abiertas

### 7.1 LLM como intérprete frente a LLM como objeto de medición — [OPEN]

Hay dos papeles distintos:

- **A. LLM como instrumento** de interpretación o generación (por ejemplo, redactar un diagnóstico).
- **B. Sistema de IA como objeto de medición**: en AI Visibility, la respuesta generada es precisamente el fenómeno
  observado.

ADR-014 establece que un LLM no produce evidencia, lo que encaja con el papel A. El papel B plantea una tensión con esa
formulación que debe resolverse más adelante, en el proceso de decisión correspondiente. Este documento no la
resuelve ni modifica ADR-014.

### 7.2 Adquisición de proveedores de IA — [OPEN]

Los proveedores de IA necesitarán mecanismos de adquisición, y las reglas de arquitectura vigentes restringen
determinados SDKs e imports en determinadas capas (`ARCHITECTURE.md` §3; ADR-010, ADR-024). Queda abierto si se usará
REST/HTTP, SDKs, excepciones arquitectónicas o una capa específica. Las reglas actuales no cambian por este documento.

## 8. Arquitectura conceptual

```text
                    PROJECT
                       │
             URL / DOMAIN + CONTEXT
                       │
                       ▼
                 ┌───────────┐
                 │    RUN    │◄──────────────────────────────┐
                 └─────┬─────┘                               │
                       ▼                                     │
             ┌───────────────────┐                           │
             │  Deterministic    │                           │
             │  Workflows        │                           │
             └─────────┬─────────┘                           │
                       ▼                                     │
                  ACQUISITION                                │
                       │                                     │
     ┌─────────────┬───┴──────────┬──────────────┐           │
     │             │              │              │           │
  Website /    First-party     Search           AI          │
  Crawlers     APIs            Intelligence   Providers     │
  (crawler,    (GSC, GA4,      (DataForSEO,   (prompts,     │
   SF…)        CrUX, PSI,      SERPs, otras)   modelos)     │
               GBP…)                                         │
     └─────────────┴───────┬──────┴──────────────┘           │
                           ▼                                 │
                     RAW ARTIFACTS                           │
                           ▼                                 │
                     NORMALIZATION                           │
                           ▼                                 │
                 EVIDENCE / PROVENANCE                       │
                           │                                 │
     ┌──────────┬──────────┼───────────┬────────────┐        │
     ▼          ▼          ▼           ▼            ▼        │
 Technical   Search     Search        AI         Local &     │
 & On-page   Perform.   Intel.     Visibility    Entity      │
     └──────────┴──────────┼───────────┴────────────┘        │
                           ▼                                 │
                    METRICS / RULES                          │
                           ▼                                 │
                       FINDINGS                              │
                           │                                 │
                  ┌────────┴────────┐                        │
                  ▼                 ▼                        │
              DIAGNOSIS      BUSINESS IMPACT                 │
                  └────────┬────────┘                        │
                           ▼                                 │
                    RECOMMENDATIONS                          │
                           ▼                                 │
                      ACTION PLAN                            │
                           ▼                                 │
               REPORT / DASHBOARD / API                      │
                           ▼                                 │
                     REMEASUREMENT ──────── NEW RUN ─────────┘

  ┌──────────────────────────────────────────────────────────────┐
  │ Agentic Layer (futura): LangGraph                            │
  │ Orquesta workflows y capacidades existentes; no los sustituye │
  └──────────────────────────────────────────────────────────────┘
  Transversal: Evaluation harness · Observability (LangSmith, no source of truth)
               · Credenciales y confidencialidad · Coste
```

- **[DECIDED + ADR]** `Source → Collection → RawArtifact → Normalization` y la separación de Run (ADR-025, ADR-033,
  ADR-034, ADR-040, ADR-041).
- **[DIRECTION]** Cinco dominios de análisis, Business Impact en paralelo a Diagnosis, bucle de remeasurement como
  capacidad de producto, capas transversales.
- **[DIRECTION]** La capa agentic es una capa superior futura. Opera sobre workflows y capacidades deterministas
  existentes; no escribe evidencia ni sustituye el núcleo. Sus límites concretos se especificarán cuando se aborde.

## 9. Evidence, provenance y estatus epistemológico

**[DECIDED + ADR]** El sistema preserva, para cada resultado:

- fuente (Source) y adquisición (Collection, RawArtifact con su hash);
- normalización (normalizer, versión, `NormalizationOutcome`);
- versión de catálogos y componentes;
- contexto temporal (cuándo se adquirió y sobre qué periodo);
- relación entre raw y objetos normalizados;
- trazabilidad hasta observaciones, findings y recomendaciones.

(ADR-005, ADR-026, ADR-033, ADR-034, ADR-039, ADR-041.) La naturaleza de la evidencia (`EvidenceNature`) y su origen
(`ProducerType`) son ejes separados (ADR-014); la semántica de `confidence` está fijada en ADR-013.

**[DIRECTION] Estatus epistemológico de las afirmaciones de producto**, como eje separado de `EvidenceNature`:

| Estatus | Significado |
|---|---|
| OBSERVED | medido directamente por una fuente |
| DERIVED | calculado de forma determinista a partir de datos observados |
| ESTIMATED | calculado con supuestos explícitos o procedente de un modelo de terceros |
| INFERRED | conclusión interpretativa a partir de evidencia |

Una estimación nunca se presenta como observación. Su forma técnica (dónde vive el eje y cómo se relaciona con
`EvidenceNature`, `measurement_kind` y `confidence`) está sin especificar.

### Business Impact

**[DIRECTION]** Capacidad propia, en paralelo a Diagnosis:

- consume observaciones, métricas derivadas, findings y diagnósticos;
- alimenta la priorización, las recomendaciones y el action plan;
- con GSC y GA4 puede producir impacto OBSERVED o DERIVED; sin ellas solo ESTIMATED, con supuestos explícitos;
- nunca mezcla automáticamente impacto estimado con evidencia observada.

## 10. Outputs del producto

**[DIRECTION]** Outputs principales: resultados de auditoría, findings, diagnosis, business impact, recommendations,
action plans, reports, dashboard, historial de Runs, comparaciones entre Runs, remeasurement y API.

La superficie de producto evoluciona sin rediseñar el núcleo de datos:

```text
CLI / report  →  proyectos e historial  →  API / dashboard  →  plataforma web completa
```

Esto es posible porque el núcleo ya separa contratos, storage y presentación (ADR-012, ADR-020, ADR-023: el informe
es un manifiesto de referencias que un `ReportAssembler` resuelve). Si la evolución exige cambios de almacenamiento,
se revisan por ADR (ADR-032, almacenamiento columnar, sigue diferida).

## 11. Evolución agentic

**[DIRECTION]** Dirección de evolución del producto, no un roadmap técnico cerrado:

| Fase | Contenido |
|---|---|
| 1 | Workflows deterministas |
| 2 | Análisis + reglas + findings + reports |
| 3 | Inteligencia multi-fuente |
| 4 | Evaluation harness |
| 5 | Interpretación asistida por LLM, evaluada |
| 6 | Orquestación agentic con LangGraph |
| 7 | Ejecución de acciones + validación + remeasurement |

Cada paso se apoya en el anterior. Un agente solo entra donde supere a un workflow fijo, medido con el harness
([DECIDED] principio de secuencia de `ROADMAP.md`). Las decisiones de un agente deben quedar registradas y ser
trazables. El nivel de automatización de acciones es [OPEN] (§14.5).

## 12. Roadmap por vertical slices

**[DIRECTION]** Dirección de producto, **no** una autorización de implementación. Cada slice pasa por su propio ciclo
SDD.

| Slice | Contenido |
|---|---|
| 0 — Foundations | SPEC-PIPE-001 (implementación autorizada, en curso), SPEC-PIPE-002, Run, motor de reglas mínimo e informe |
| 1 | URL / crawl → normalization → Technical SEO → findings → recommendations → report |
| 2 | Search Intelligence con DataForSEO y, después, otras fuentes de Search Intelligence |
| 3 | GSC / GA4 / CrUX / PSI + historial de Runs + business impact |
| 4 | AI Visibility / GEO y Local & Entity, según decisiones posteriores |
| Antes de LLM críticos | Evaluation harness |
| Después | Diagnóstico asistido por LLM |
| Finalmente | Capa agentic (LangGraph / LangSmith) |

- DataForSEO no se convierte en dependencia del núcleo: el slice 2 añade una Source y su dominio, no cambia el core.
- El orden posterior al slice 0 es [OPEN] (§14.2). La secuencia vigente en `ROADMAP.md` (infraestructura genérica →
  vertical slice del crawler → GSC → GEO) no se modifica con este documento.

## 13. Out of scope / non-goals

El producto **no** pretende, al menos inicialmente:

- hacer ingeniería inversa de ChatGPT, Gemini, Perplexity ni de otros sistemas de IA;
- convertir LangGraph en el dominio central;
- usar LLMs para sustituir reglas deterministas cuando no sea necesario;
- tratar todas las fuentes como un único modelo semántico;
- asumir que una URL proporciona toda la información necesaria;
- presentar hipótesis como observaciones, ni estimaciones como hechos;
- convertir una métrica en un finding sin reglas o interpretación explícitas;
- acoplar el producto estructuralmente a un único proveedor, como DataForSEO.

## 14. Open product decisions

Todas **[OPEN]**. Este documento no las resuelve.

1. Plataforma para consultor frente a SaaS-first.
2. Orden definitivo de los verticales después del slice 0.
3. Arquitectura exacta de la adquisición de proveedores de IA (§7.2).
4. Tratamiento formal del LLM como objeto de medición frente a intérprete (§7.1).
5. Nivel de automatización de acciones.
6. Modelo comercial y packaging.
7. Rendering de JavaScript.
8. Alcance exacto de Search Intelligence y combinación de DataForSEO con otras fuentes.

## 15. Gobernanza del documento

- Refleja decisiones [DECIDED + ADR]; no las crea ni las modifica.
- Una [DIRECTION] no es una decisión de arquitectura: se convierte en ella solo mediante especificación y ADR.
- Una [OPEN] no se resuelve de forma implícita por aparecer en un diagrama o un slice.
- No reabre decisiones aceptadas (ADR-001…ADR-041, separación Source / Collection / RawArtifact / Run, núcleo
  determinista, evidencia trazable, ciclo SDD con VERIFY → DECIDE → AUTHORIZE, prohibición de resolver decisiones
  abiertas con abstracciones especulativas).
- Se actualiza cuando cambia una decisión de producto, no cuando cambia un detalle técnico.

## 16. Relationship with current architecture

`PRODUCT_VISION.md`:

- **orienta** el desarrollo y sirve de criterio para priorizar especificaciones;
- **no sustituye** las especificaciones (`docs/specifications/`);
- **no sustituye** los ADRs (`docs/DECISIONS.md`);
- **no autoriza** implementación (`PROJECT_STATE.md` registra el gate vigente);
- **no modifica** contratos técnicos ni reglas de arquitectura (`ARCHITECTURE.md`, import-linter);
- **no redefine** decisiones ya aceptadas.

Las especificaciones y los ADRs siguen siendo la autoridad para las decisiones técnicas. `ROADMAP.md` sigue siendo la
secuencia técnica vigente; cualquier cambio de orden derivado de esta visión se decide y se registra allí por el
proceso habitual.
