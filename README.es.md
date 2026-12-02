# Agentic SEO Toolkit

**Una plataforma de auditoría SEO, GEO y de visibilidad en IA basada en evidencia, construida a partir de
especificaciones, en la que cada hallazgo se puede trazar hasta el dato original exacto que lo respalda.**

> **Estado: en desarrollo activo, pre-alfa.** La infraestructura de adquisición y normalización está implementada y
> probada; los dominios de análisis están especificados o planificados. Este repositorio muestra cómo se está diseñando
> y construyendo el sistema, no un producto terminado. Ver [Estado](#estado-de-un-vistazo) y
> [`PROJECT_STATE.md`](PROJECT_STATE.md).
>
> *Read in English: [README.md](README.md).*

---

## Por qué existe este proyecto

La mayoría de las auditorías SEO y GEO mezclan tres cosas que deberían ir separadas: **qué dicen los datos**, **qué
cree alguien que significan** y **qué habría que hacer**. Las cifras de una presentación rara vez se pueden trazar
hasta el export del que salieron, la misma auditoría ejecutada dos veces no da el mismo resultado, y las auditorías
generadas con IA suenan seguras sin enseñar su evidencia.

Agentic SEO Toolkit intenta resolverlo desde la arquitectura:

- **Entra una URL o dominio con su contexto de proyecto; salen acciones priorizadas y respaldadas por evidencia.** El
  contexto importa: marca, competidores, mercados, idiomas, cuentas conectadas y conjuntos de prompts determinan qué
  se puede analizar con honestidad.
- **Cada recomendación es trazable**: Recomendación → Diagnóstico → Finding → Evidencia → objeto normalizado → dato
  raw (direccionado por sha256) → adquisición → fuente.
- **Núcleo determinista primero.** Adquisición, normalización, métricas y reglas son reproducibles y explicables sin
  LLM. Los modelos de lenguaje y los agentes llegan después, por encima, y solo donde un sistema de evaluación
  demuestre que superan a un workflow fijo.
- **Honestidad epistémica.** El sistema distingue afirmaciones *observadas*, *derivadas*, *estimadas* e *inferidas*,
  y nunca trata "sin datos" como "cero".

### Alcance objetivo: cinco dominios

| Dominio | Pregunta que responde | Evidencia típica |
|---|---|---|
| SEO técnico y on-page | ¿Pueden los buscadores y los crawlers de IA descargar, renderizar, indexar y entender el sitio? | crawler propio, exports de crawlers, datos de rendimiento de campo y laboratorio |
| Search performance | ¿Cómo rinde realmente el sitio en búsqueda? | Search Console, analítica |
| Search intelligence | ¿Cómo es el entorno de búsqueda (SERPs, keywords, competidores, features)? | proveedores de datos de SERP y keywords |
| Visibilidad en IA / GEO | ¿Cómo aparece una marca, se cita o se recomienda en respuestas de IA? | respuestas de IA obtenidas con un conjunto de prompts versionado |
| Local y entidad | ¿Es coherente y está presente la entidad en fichas y directorios? | perfiles de negocio, plataformas de listings |

Los dominios **comparten la infraestructura de evidencia, pero no sus modelos**: search performance y visibilidad en
IA nunca comparten métricas ni lógica de análisis. Dirección de producto:
[`docs/PRODUCT_VISION.md`](docs/PRODUCT_VISION.md) (borrador).

---

## Estado de un vistazo

*Último estado validado: noviembre de 2026 (el desarrollo está en pausa en un punto de control limpio).*

| Área | Estado | Dónde mirar |
|---|---|---|
| Fase 0: arquitectura, contratos tipados, vertical slice offline (CSV sintético → datos normalizados → métrica → regla → finding → informe JSON con comprobación de integridad) | **Implementado y validado** | [`docs/PHASE0_REPORT.md`](docs/PHASE0_REPORT.md), `tests/test_vertical_slice.py` |
| Infraestructura de adquisición: `Source` → `Collection` (ciclo de vida, intentos, huella de la petición) → `RawArtifact`; storage append-only; aislamiento por proyecto | **Implementado y validado** | ADR-033, ADR-034, `src/agentic_seo/storage/` |
| Crawler nativo: descarga HTTP, inventario de crawl, robots.txt (RFC 9309), sitemaps, informe de cobertura, límites de cortesía | **Implementado y validado** | ADR-035, `src/agentic_seo/collectors/`, `src/agentic_seo/web/` |
| Modelo normalizado de crawl: `CrawlResource`, `HttpResponseFacts`, `HtmlDocument`, `Link`; ids deterministas; escrituras idempotentes | **Implementado y validado** | ADR-036, ADR-037, `src/agentic_seo/normalizers/http_exchange.py` |
| Contratos genéricos de adquisición y normalización (SPEC-PIPE-001) | **Verificada y autorizada; capa L0 implementada y validada; siguen L1–L5** | [`docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md`](docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md) |
| Entrada al análisis: `Run`, `Observation`, `Analyzer`, `Rule` (SPEC-PIPE-002) | **En revisión** | [`docs/specifications/ANALYSIS_ENTRY.md`](docs/specifications/ANALYSIS_ENTRY.md) |
| Integración de exports de crawlers de escritorio (CSV) | **Especificada, bloqueada por evidencia, aparcada** | [`docs/specifications/SF_INTEGRATION.md`](docs/specifications/SF_INTEGRATION.md) |
| Dominios search performance, search intelligence, visibilidad en IA, local y entidad | **Diseñados (fuentes, modelos, prioridades); no implementados** | `docs/SOURCE_*.md`, [`docs/SEARCH_INTELLIGENCE.md`](docs/SEARCH_INTELLIGENCE.md) |
| Interpretación con LLM, agentes | **No iniciados a propósito**: condicionados a un sistema de evaluación | [`docs/ROADMAP.md`](docs/ROADMAP.md) |

**Controles de calidad (ejecución local, Python 3.13):** 653 tests en verde (1 test de red real omitido a propósito) ·
`ruff` limpio · `mypy` limpio (estricto en modelos y protocolos) · `import-linter`: 8/8 contratos de arquitectura.
Los mismos controles se ejecutan en CI en cada push.

**Tamaño:** ~6k líneas de Python en `src/`, ~5k líneas de tests, ~11k líneas de documentación de diseño, 43 registros
de decisiones de arquitectura (ADR), 3 especificaciones formales y 55 JSON Schemas generados.

---

## Arquitectura

Pipeline objetivo. El color indica el estado actual.

```mermaid
flowchart TD
    IN["URL / dominio + contexto de proyecto"]
    RUN["Run · workflows deterministas"]
    ACQ["Adquisición<br/>Source → Collection → RawArtifact"]
    NORM["Normalización por Collection<br/>+ NormalizationOutcome"]
    EV["Evidencia y provenance"]
    TECH["SEO técnico y on-page"]
    PERF["Search performance"]
    INTEL["Search intelligence"]
    AIV["Visibilidad en IA / GEO"]
    LOC["Local y entidad"]
    RULES["Métricas y reglas (deterministas)"]
    FIND["Findings"]
    DIAG["Diagnóstico"]
    IMPACT["Impacto de negocio"]
    REC["Recomendaciones → plan de acción"]
    OUT["Informe · dashboard · API"]
    REM["Re-medición → nuevo Run"]
    AGENT["Capa agéntica (futura, condicionada a evaluación)"]

    IN --> RUN
    RUN --> ACQ
    ACQ --> NORM
    NORM --> EV
    EV --> TECH
    EV --> PERF
    EV --> INTEL
    EV --> AIV
    EV --> LOC
    TECH --> RULES
    PERF --> RULES
    INTEL --> RULES
    AIV --> RULES
    LOC --> RULES
    RULES --> FIND
    FIND --> DIAG
    FIND --> IMPACT
    DIAG --> REC
    IMPACT --> REC
    REC --> OUT
    OUT -.-> REM
    REM -.-> RUN
    AGENT -.-> RUN

    classDef done fill:#1f7a4d,stroke:#145233,color:#ffffff
    classDef progress fill:#b7791f,stroke:#7c5212,color:#ffffff
    classDef planned fill:#4a5568,stroke:#2d3748,color:#ffffff
    class ACQ,EV done
    class NORM,RUN,RULES,FIND,OUT progress
    class IN,TECH,PERF,INTEL,AIV,LOC,DIAG,IMPACT,REC,REM,AGENT planned
```

<sub>Verde: implementado y validado · ámbar: implementado en parte (existen los contratos y un slice funcional; la
versión genérica está en curso) · gris: especificado o planificado.</sub>

### Capas y las reglas que las separan

```text
DATOS RAW        inmutables, direccionados por contenido (sha256), guardados por adquisición
   ↓ collectors      solo adquieren; nunca interpretan
NORMALIZADOS     modelos tipados, ids deterministas, campos "no autoritativos" explícitos
   ↓ normalizers     funciones puras de los bytes raw; un registro de resultado por normalización
ANÁLISIS         observaciones y métricas, sin juicios
   ↓ analyzers
REGLAS           comprobaciones deterministas con parámetros tipados → findings + evidencia
   ↓ rules
FINDINGS → DIAGNÓSTICO → RECOMENDACIÓN   (interpretación con LLM solo más adelante, y evaluada)
   ↓
INFORME          manifiesto de revisiones fijadas, ensamblado y con comprobación de integridad
```

Estas fronteras **se comprueban, no solo se documentan**: 8 contratos de `import-linter` (ejecutados como test)
prohíben, por ejemplo, que la capa de modelos importe nada más, que una capa importe otra posterior o que las capas
deterministas importen SDKs de LLM. Ver [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Cómo se planifica y se ejecuta el trabajo

Este proyecto es también un experimento de **ingeniería asistida por IA con disciplina**: el código se escribe junto a
un agente de programación con IA (Claude Code), pero cada paso pasa por puntos de decisión humanos explícitos.

### Ciclo guiado por especificaciones

```text
DISCOVER → SPECIFY → VERIFY → DECIDE → AUTHORIZE → IMPLEMENT → TEST → VALIDATE → FREEZE
```

- No se implementa nada sin una especificación en estado `VERIFIED` y una decisión explícita `AUTHORIZED`.
- Una verificación nunca acepta decisiones ni autoriza código; las preguntas abiertas se registran, no se resuelven en
  silencio.
- La implementación se hace **por capas con puntos de control** (en SPEC-PIPE-001: L0 → L5). Cada capa se implementa,
  se prueba y se valida contra la especificación antes de empezar la siguiente. Si una capa falla, el trabajo se
  detiene y el problema se clasifica (defecto de implementación, contradicción de la especificación, contrato que
  falta, decisión sin resolver, defecto del test).

### Decisiones y especificaciones

- [`docs/DECISIONS.md`](docs/DECISIONS.md): **43 registros de decisiones de arquitectura** (ADR-001 … ADR-043). Cada
  uno recoge contexto, problema, alternativas, decisión, consecuencias e invariantes. ADR-032 está diferida
  formalmente, ADR-042 y ADR-043 están propuestas y el resto, aceptadas.
- [`docs/specifications/`](docs/specifications): especificaciones formales con contratos, invariantes y criterios de
  aceptación enlazados a tests. SPEC-PIPE-001 pasó tres rondas de verificación antes de aceptarse.
- [`PROJECT_STATE.md`](PROJECT_STATE.md): la fuente única de verdad sobre qué está decidido, verificado, implementado y
  qué viene después. [`docs/checkpoints/`](docs/checkpoints): notas de traspaso entre sesiones de trabajo.

### Reglas para el agente de IA

[`AGENTS.md`](AGENTS.md) es el manual que el agente debe seguir: nada de implementar sin especificación, etiquetas
epistémicas en cada afirmación (hecho / observación / inferencia / hipótesis), "incertidumbre → parar", un formato fijo
para reportar contradicciones, reglas de confidencialidad de datos y ningún commit sin indicación del propietario. En
[`.claude/skills/`](.claude/skills) hay dos skills reutilizables de solo análisis: una para decisiones de arquitectura y
otra como control previo antes de integrar cualquier fuente de datos externa.

### Gobierno de datos

Ningún dato de cliente, dominio rastreado ni credencial entra en el repositorio, los tests o la documentación. Los
fixtures son sintéticos (`example.com`) y los exports reales viven en carpetas ignoradas por git. Los tests bloquean el
acceso a la red (regla T-17). Ver [`docs/DATA_GOVERNANCE.md`](docs/DATA_GOVERNANCE.md).

---

## Aspectos de ingeniería destacados

| Tema | Qué se hizo | Referencia |
|---|---|---|
| Datos raw inmutables y trazables | bytes raw guardados por adquisición y direccionados por sha256; entidades con revisiones append-only; proyectos aislados en el storage | ADR-009, ADR-019, ADR-033, ADR-034, `storage/filesystem.py` |
| Adquirir no es analizar | `Source`, `Collection`, `RawArtifact` y `Run` son conceptos separados con ciclos de vida separados | ADR-025, ADR-026 |
| Normalización reproducible | ids deterministas a partir solo de entradas declaradas; escrituras idempotentes (mismos datos = no-op, datos distintos = conflicto) | ADR-036, ADR-037 |
| Taxonomía de fallos | fallo del marco → registro `rejected`; unidad defectuosa → descarte contabilizado; fallo del sistema → excepción, nada persistido; un defecto de lo que envió la fuente es un dato, no un error | ADR-039, ADR-041 |
| Ausencia explícita | un campo puede ser `not_supported`, `not_available` (con motivo) o `mapping_unverified`; la falta de datos nunca se lee como cero | ADR-028, ADR-036, ADR-039 |
| Crawler cortés y reproducible | robots.txt según RFC 9309, límite de frecuencia, user agent y límites explícitos, todo dentro de la huella de la petición; informe de cobertura de unidades fallidas y omitidas | ADR-035 |
| Tipos de medición | 13 tipos cerrados (campo, laboratorio, observación de crawl, observación de SERP, estimación de terceros, respuesta de IA…) que no se pueden mezclar en silencio | `docs/COLLECTOR_ARCHITECTURE.md` §7 |
| La confianza no es verdad | `confidence` declara siempre su método; la confianza que declara un LLM sobre sí mismo no cuenta | ADR-013 |
| Evidencia en dos ejes | la naturaleza (observacional, experimental, derivada) va separada del origen (collector, regla, humano…); un LLM no produce evidencia | ADR-014 |
| Arquitectura como tests | contratos de imports, incluido uno propio que prohíbe submódulos concretos de SDKs en las capas deterministas | ADR-010, ADR-024, `tools/import_contracts.py` |

---

## Recorrido de 10 minutos para revisores

1. [`PROJECT_STATE.md`](PROJECT_STATE.md): dónde está el proyecto y por qué.
2. [`docs/PRODUCT_VISION.md`](docs/PRODUCT_VISION.md): qué pretende llegar a ser.
3. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) y [`docs/DECISIONS.md`](docs/DECISIONS.md) (empezar por ADR-025 y
   ADR-034 a ADR-041).
4. [`docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md`](docs/specifications/PIPELINE_ACQUISITION_NORMALIZATION.md):
   una especificación completa con contratos, invariantes, plan por capas y criterios de aceptación.
5. Código: [`models/collection.py`](src/agentic_seo/models/collection.py),
   [`storage/filesystem.py`](src/agentic_seo/storage/filesystem.py),
   [`collectors/native_crawler.py`](src/agentic_seo/collectors/native_crawler.py),
   [`normalizers/http_exchange.py`](src/agentic_seo/normalizers/http_exchange.py),
   [`models/normalization.py`](src/agentic_seo/models/normalization.py).
6. Tests: [`tests/test_acquisition.py`](tests/test_acquisition.py),
   [`tests/test_crawl_normalization.py`](tests/test_crawl_normalization.py),
   [`tests/test_architecture.py`](tests/test_architecture.py).

La documentación de diseño está en español. Los documentos clave también tienen versión en inglés (`*.en.md`):
visión de producto, arquitectura, modelo de datos y roadmap; `PROJECT_STATE.md` está en inglés. El código, los
identificadores, los docstrings y los mensajes de commit están en inglés.

---

## Mapa del repositorio

```text
src/agentic_seo/
├── models/        contratos de datos tipados (Pydantic v2); no importa nada más del paquete
├── protocols.py   interfaces de capa (Collector, Normalizer, Analyzer, Rule, Interpreter, Repository, Reporter)
├── collectors/    crawler nativo, runner de adquisición y ciclo de vida, transporte HTTP (stdlib + fake), reloj
├── web/           lógica web pura: normalización de URLs, robots.txt, sitemaps, extracción HTML, cabeceras, enlaces
├── normalizers/   normalizer de crawl (intercambio HTTP → CrawlResource / HtmlDocument); normalizer CSV de la Fase 0
├── analyzers/     analyzer del slice de la Fase 0
├── rules/         regla del slice de la Fase 0
├── storage/       repositorio en filesystem: entidades append-only, raw por adquisición, escrituras idempotentes
├── reports/       ensamblador de informes (manifiesto fijado + comprobaciones de integridad) y reporter JSON
├── catalog/       catálogo controlado de códigos de finding
├── settings.py    configuración (defaults < YAML < entorno)
├── logging.py     logging estructurado en JSON con redacción de secretos
└── agents/ workflows/ interpreters/ sources/   reservados para fases posteriores, vacíos a propósito
tests/             653 tests: modelos, contratos, arquitectura, crawler, normalización, storage, provenance, slice
docs/              arquitectura, decisiones, especificaciones, roadmap, fuentes, modelo de datos, schemas/
scripts/           exportación de JSON Schemas
tools/             contrato propio de import-linter
```

---

## Puesta en marcha

Requiere Python ≥ 3.11 (el CI usa 3.13). No hacen falta credenciales, cuentas ni acceso a la red.

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"     # Windows: .venv\Scripts\python
.venv/bin/python -m pytest                      # incluye el vertical slice de extremo a extremo
.venv/bin/lint-imports                          # 8 contratos de arquitectura
.venv/bin/ruff check src tests scripts tools
.venv/bin/mypy
.venv/bin/python scripts/export_schemas.py      # regenera docs/schemas/
```

El vertical slice se ejecuta en `tests/conftest.py::run_vertical_slice` y lo comprueban `tests/test_vertical_slice.py`
y `tests/test_provenance.py`. Configuración opcional: copiar `config/project.example.yaml` a `config/<proyecto>.yaml`
y `.env.example` a `.env`.

---

## Roadmap (dirección, no compromiso)

| Paso | Contenido |
|---|---|
| 0 · Cimientos | capas L1–L5 de SPEC-PIPE-001 (catálogos, contrato de collector, driver de normalización, índices de storage, tests de contrato) y después SPEC-PIPE-002 (Run, Observation, entrada al análisis) |
| 1 | URL → crawl → normalización → análisis de SEO técnico → findings → recomendaciones → informe |
| 2–4 | Search intelligence, search performance con impacto de negocio e histórico, visibilidad en IA, local y entidad (orden aún abierto) |
| Antes de cualquier uso crítico de LLM | Sistema de evaluación: gold sets, anotación humana, controles de calidad |
| Más adelante | Diagnóstico asistido por LLM (evaluado) y después una capa de orquestación agéntica sobre los workflows deterministas |

Detalle: [`docs/ROADMAP.md`](docs/ROADMAP.md) y [`docs/PRODUCT_VISION.md`](docs/PRODUCT_VISION.md) §12.

---

## Proyectos relacionados

- **AI Search Diagnostic Lab**: un laboratorio de investigación controlado que construye su propio corpus, su ground
  truth y sus pipelines de recuperación para estudiar cómo se recupera y se usa la evidencia, sin consultar motores
  de IA reales. Su metodología orienta el enfoque de evaluación de este proyecto (publicación en preparación).
- **GEO Gauntlet**: una metodología para medir cómo aparece una marca en respuestas generadas por IA: diseño de
  prompts, repeticiones, puntuación e informe (publicación en preparación).

## Autor y licencia

Diseñado y construido por **Emanuel (SEO as Code)**.

Copyright © 2026. Todos los derechos reservados. El código se publica para que se pueda leer y evaluar; no se concede
licencia de reutilización. Ver [`LICENSE`](LICENSE). Para preguntas o permisos, contactar con el autor a través de
GitHub.
