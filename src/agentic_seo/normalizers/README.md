# normalizers

Transforman raw heterogéneo en entidades internas. **No** aplican umbrales, juicios, métricas ni agregados.

- Contrato genérico: `protocols.Normalizer[T].normalize(artifact: RawArtifact) -> list[T]` (un raw de entrada).
- Cada salida lleva `provenance` de adquisición (`run_id = None`) = provenance de los raws + paso `normalizer`.
- `gsc_csv.py`: CSV de rendimiento GSC → `SearchPerformance` (vertical slice de la Fase 0).
- `http_exchange.py` (ADR-036, 1B.3a): frontera propia del crawl nativo, porque un intercambio HTTP son **dos**
  raws (sobre + cuerpo). `resolve_exchanges` → `HttpExchangeNormalizer.normalize_exchange` → `CrawlResource` y,
  si hay representación HTML (sea cual sea el estado HTTP), `HtmlDocument` con sus `Link`. Identidad y `step_id`
  deterministas; persistencia con `put_idempotent` (ADR-037). Lee bytes solo con `read_raw_bytes`.
