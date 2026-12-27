from pathlib import Path

import pytest

from evals.metrics import aggregate, score
from evals.queries import read_queries
from evals.run import markdown


def test_markdown_preserves_misses_and_depth() -> None:
    result = {
        "dataset": "synthetic",
        "queries": 2,
        "corpus_size": 20,
        "metrics": {"hybrid": aggregate([score([1], {1}), score([], {2})])},
        "queries_with_top_10_hit": {"hybrid": 1},
    }
    report = markdown(result)
    assert "| hybrid | 0.500000 | 0.500000 | 0.500000 | 1 |" in report
    assert "100 returned hits" in report


@pytest.mark.parametrize("labels", ["[1,1]", "[0]", '["1"]', "null"])
def test_bad_judgments(tmp_path: Path, labels: str) -> None:
    path = tmp_path / "manual.jsonl"
    path.write_text('{"query":"example","relevant_source_ids":' + labels + "}")
    with pytest.raises(ValueError):
        read_queries(path)


def test_manual_multiple_positives(tmp_path: Path) -> None:
    path = tmp_path / "manual.jsonl"
    line = '{"query":"quiet music","relevant_source_ids":[2,3]}'
    path.write_text(line)
    assert read_queries(path)[0].relevant_source_ids == [2, 3]
    path.write_text(line + "\n" + line)
    with pytest.raises(ValueError):
        read_queries(path)
