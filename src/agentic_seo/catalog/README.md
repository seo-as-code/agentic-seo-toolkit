# catalog

Catálogo controlado de códigos de finding (`finding_codes.yaml`). Base del futuro rule engine.

- Fase 0: `SEARCH.CTR_BELOW_EXPECTED` (implementado) + 4 ejemplos documentados (`implemented: false`).
- Las reglas lo validan con `catalog.get_code`; el modelo `Finding` no depende del catálogo.
