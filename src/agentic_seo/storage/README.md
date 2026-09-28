# storage

Persistencia en filesystem (ADR-009, ADR-019, ADR-022). Implementa `protocols.Repository`.

```text
<storage.path>/<project_id>/
├── objects/<ModelName>/<id>.jsonl   una línea por revisión, append-only
└── runs/<run_id>/
    ├── raw/<sha256><ext>            inmutable
    └── state.json                   WorkflowState
```

- `put` exige revisión = última + 1; `get(model, id, revision=None)` devuelve la última o la pedida.
- `ingest_file(path, collection=...)` copia el raw a `collections/<collection_id>/raw/`, calcula el sha256 y devuelve un `RawArtifact` (sin run) con el paso `collector`.
- `RawArtifact.raw_location` es un URI `file://` absoluto, legible sin depender de storage.
- Previsto: Parquet + DuckDB (Fase 2). Un fichero por entidad no escala a millones de filas.
