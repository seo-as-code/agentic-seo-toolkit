"""Export JSON Schema for every public model to docs/schemas/ (spec §5).

python scripts/export_schemas.py [output_dir]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from agentic_seo.models import PUBLIC_MODELS, AgenticBaseModel
from agentic_seo.protocols import RuleParams

DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "schemas"


def export_schemas(output_dir: Path = DEFAULT_OUTPUT) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    models: tuple[type[AgenticBaseModel], ...] = (*PUBLIC_MODELS, RuleParams)
    for model in models:
        path = output_dir / f"{model.__name__}.schema.json"
        path.write_text(json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    for p in export_schemas(target):
        print(p)
