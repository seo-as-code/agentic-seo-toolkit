# analyzers

Calculan métricas/features sobre datos normalizados. Protocolo: `protocols.Analyzer` (`analyze(data, run) -> list[Metric]`).

- **No** emiten findings: eso es de `rules/`.
- Cada `Metric` lleva provenance compuesto (entradas + paso `analyzer`).
- Fase 0: `search_ctr.py` (CTR e impresiones por página/consulta).
