# interpreters

Capa LLM futura (Fase 5): `Finding` + `Evidence` → borradores de `Diagnosis`. Protocolo: `protocols.Interpreter`.

- Cada diagnóstico producido por LLM exige `llm_call_id` (`LLMCall`).
- Un interpreter **no** crea `Evidence` (ADR-014) y no puede usar `llm_self_reported` como `confidence_method` (ADR-013).
- No se introduce sin el harness de evaluación de la Fase 4.
- Fase 0: vacío (se comprueba en un test).
