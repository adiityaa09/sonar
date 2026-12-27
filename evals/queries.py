import json
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StringConstraints

ROOT = Path(__file__).resolve().parent
SYNTHETIC = ROOT / "queries_synthetic.jsonl"
MANUAL = ROOT / "queries_manual.jsonl"


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
    relevant_source_ids: list[PositiveInt] = Field(min_length=1)


def read_queries(path: Path) -> list[Query]:
    rows = []
    seen = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            case = Query.model_validate(json.loads(line))
        except ValueError:
            raise ValueError(f"Invalid query or missing judgments on line {line_no}") from None
        key = case.query.casefold()
        if key in seen or len(set(case.relevant_source_ids)) != len(case.relevant_source_ids):
            raise ValueError(f"Duplicate query or judgment on line {line_no}")
        seen.add(key)
        rows.append(case)
    if not rows:
        raise ValueError("No labeled queries")
    return rows
