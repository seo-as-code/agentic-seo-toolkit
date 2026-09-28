# rules

Reglas deterministas: métricas + umbrales → `RuleResult(findings, evidence)`. Protocolo: `protocols.Rule`.

- Umbrales en config (`settings.rules.<id corto>`), validados con el `params_model` de la regla vía `rules.params_from_config`. Las reglas no importan `settings`.
- Cada finding usa un código de `catalog/finding_codes.yaml`, lleva `rule_id`/`rule_version` y `confidence_method=deterministic`.
- Sin LLM (contrato de import-linter).
- Fase 0: `ctr_opportunity.py` → `SEARCH.CTR_BELOW_EXPECTED`.
