# collectors

Obtienen datos de una fuente y guardan el raw inmutable. Protocolo: `protocols.Collector` (`collect(project, run) -> Source`).

- **No** transforman ni diagnostican.
- Protocolo: `collect(project, collection) -> list[RawArtifact]`. Los raws van a `collections/<collection_id>/raw/` y nunca llevan run (ADR-033).
- Registran su paso con `producer_type=collector` (ver `storage.FilesystemRepository.ingest_file`).
- No pueden importar librerías de LLM ni capas posteriores (import-linter).
- Fase 0: vacío. En Fase 1: adapters sobre `scripts/gsc/gsc_fetch.py`, `scripts/ga4/ga4_extract.py`, CrUX y exportaciones de Screaming Frog (ver `docs/REUSE_INVENTORY.md`).
