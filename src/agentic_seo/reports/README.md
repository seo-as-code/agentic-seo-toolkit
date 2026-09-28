# reports

- `assembler.py`: `build_audit_report` fija `id@revision` y calcula `content_hash`; `ReportAssembler.assemble` resuelve, valida integridad y los validadores diferidos (ADR-020), y devuelve `AuditReportView` (con índice de lineage inverso).
- `json_report.py`: `JsonReporter` + `write_rendered` → `<output_path>/<project_id>/<report_id>.json`.
- Formatos futuros: Markdown, HTML, PDF, ES/EN, informe ejecutivo. Un bundle autocontenido es responsabilidad de un `Reporter`.
