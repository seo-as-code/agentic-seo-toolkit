# workflows

Procesos completos, deterministas antes que agentic. Ejemplo futuro:

```text
Discovery → Technical Audit → Content Audit → Entity Audit → GEO Audit → Diagnosis → Recommendations
```

- Estado: `models.WorkflowState` (JSON, independiente del orquestador), persistido en `runs/<run_id>/state.json`.
- Fase 0: vacío. El vertical slice lo orquesta el test (`tests/conftest.py`).
