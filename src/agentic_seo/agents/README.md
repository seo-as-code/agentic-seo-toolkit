# agents

Espacio arquitectónico para agentes futuros (Fase 7). Ciclo previsto:

```text
observe WorkflowState → select action (ToolSpec) → call tool → receive ToolResult → evaluate → next action
```

- Solo donde superen a un workflow determinista, medido con el harness de la Fase 4.
- Nadie importa `agents` (import-linter).
- Fase 0: vacío. Sin prompts, sin loops y sin LangGraph/LangChain.
