# sources

Descriptores de fuentes externas (GSC, GA4, CrUX, Screaming Frog, DataForSEO, SERP, Web Search, LLM).

- `Source` (entidad en `models/source.py`) = **proveedor** de datos (`gsc`, `screaming_frog`, `dataforseo`…), con `source_type` (`models.enums.SourceType`). No es un fichero: lo adquirido es `RawArtifact`, y la adquisición, `Collection` (ADR-033).
- Este subpaquete sigue vacío; aquí irán los descriptores estáticos del catálogo de fuentes (ADR-027, Fase 1B.1).
- Aquí irán metadatos estáticos por fuente (límites de API, versión, dimensiones disponibles), sin lógica de extracción.
