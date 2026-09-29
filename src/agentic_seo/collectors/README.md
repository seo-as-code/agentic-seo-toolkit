# collectors

Obtienen datos de una fuente y guardan el raw inmutable. **No** transforman ni diagnostican, y no
crean modelos normalizados.

- Protocolo: `protocols.Collector.collect(project, collection) -> list[RawArtifact]`. Los raws van a
  `collections/<collection_id>/raw/` y nunca llevan run (ADR-033).
- **Contrato mínimo (ADR-035):** un collector implementa `runner.AcquisitionTask.acquire` y escribe raws por el
  `RawSink`. `runner.AcquisitionRunner` lleva el ciclo de vida de la `Collection` (`requested → acquiring →
  intento + cobertura + raws → complete | partial | failed`). Se generaliza en la 1B.4.
- **HTTP:** `http_transport.HttpTransport` (Protocol), `StdlibHttpTransport` (`http.client`, real) y
  `FakeTransport` (fixtures; camino principal de los tests). El transporte no sigue redirecciones ni decodifica
  el cuerpo.
- **`native_crawler.py`:** Source `native_crawler` (`http.page_fetch`, `crawl.page_inventory`, `crawl.robots`,
  `crawl.sitemap`). Cada intercambio HTTP = RawArtifact del cuerpo + RawArtifact del sobre JSON.
- Registran su paso con `producer_type=collector`.
- No pueden importar librerías de LLM, SDKs de Google GenAI, librerías HTTP/HTML de terceros ni capas
  posteriores (import-linter).
- Pendiente: adapters sobre GSC, GA4, CrUX y exportaciones de Screaming Frog (ver `docs/REUSE_INVENTORY.md`).
