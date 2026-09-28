# normalizers

Transforman raw heterogéneo en entidades internas. Protocolo: `protocols.Normalizer[T]` (`normalize(source) -> list[T]`).

- **No** aplican umbrales ni juicios.
- Cada salida lleva `provenance` = provenance del `Source` + paso `normalizer`.
- Fase 0: `gsc_csv.py` (CSV de rendimiento GSC → `SearchPerformance`), solo para el vertical slice.
