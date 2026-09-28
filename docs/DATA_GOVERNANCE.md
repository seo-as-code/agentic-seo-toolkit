# Gobierno de datos y confidencialidad

Alineado con las reglas de confidencialidad de `geo-visibility-toolkit/AGENTS.md` (§12).

## Reglas

1. **Los datos de clientes nunca van a git.** `data/`, `output/`, `.env`, `config/*.yaml`
   (salvo `project.example.yaml`), `*.pickle` y ficheros de credenciales están en `.gitignore`.
2. **Los fixtures son siempre sintéticos o anonimizados.** `tests/fixtures/gsc_sample.csv`
   usa `example.com` (dominio reservado) y consultas inventadas.
3. **Sin nombres reales en salidas públicas.** No se usan nombres de clientes, de empresas
   a las que se ha aplicado ni de prospectos en docs, informes públicos, ejemplos ni commits.
   Se usan sectores o nombres en clave.
4. **`Project.confidentiality`** (`public` | `client_confidential` | `anonymized`) controla qué
   puede salir en un informe público. Por defecto es `client_confidential`. Un `Reporter`
   público (fase futura) debe rechazar proyectos `client_confidential`.
5. **GA4 y analítica:** solo agregados. Está prohibido almacenar IDs de usuario, client IDs,
   IPs o cualquier identificador personal en `AnalyticsData` u otro modelo.
6. **Secretos:** nunca en modelos, provenance ni logs. `agentic_seo.logging.RedactingFilter`
   redacta claves de `extra` que contienen `password`, `secret`, `token`, `api_key`,
   `authorization` o `credential`. Los parámetros que se guardan en `TransformationStep.parameters`
   no deben incluir credenciales.
7. **Métricas:** no se inventan métricas de clientes para documentos públicos.

## Retención del raw (política; no implementada en Fase 0)

- El raw es inmutable y se guarda bajo `collections/<collection_id>/raw/` con su `sha256` (ADR-033).
- Retención propuesta: el raw de proyectos `client_confidential` se conserva mientras dure el
  contrato + 90 días y después se borra junto con `collections/<collection_id>/`. Las entidades derivadas
  pueden conservarse anonimizadas.
- Borrar raw deja `RawArtifact.raw_location` sin resolver. El informe sigue siendo verificable por
  `raw_hash`, pero no se puede recalcular. Esto se documentará en `AuditReport.limitations`
  cuando se implemente.
- Implementación: fase futura, con ADR propio.
