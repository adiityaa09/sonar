from pathlib import Path

import pytest

from evals.generate import build, validate
from evals.queries import read_queries
from evals.sampling import Source, acceptable, sample_sources

SOURCE = Source(1, "Hip-Hop", ("Late_Night", "guitar"))


@pytest.mark.parametrize(
    "query",
    ["I need Hip beats now", "play a GUITAR! for me", "Something for a late walk", "too short"],
)
def test_leakage(query: str) -> None:
    assert not acceptable(query, SOURCE)


def test_sample() -> None:
    rows = [
        SOURCE,
        Source(2, "Rock", ()),
        Source(3, "unknown", ("ambient",)),
        Source(4, "Jazz", ("cool",)),
    ]
    assert sample_sources(rows, 2) == sample_sources(rows[::-1], 2)
    with pytest.raises(ValueError):
        sample_sources(rows, 3)


def test_cache(tmp_path: Path) -> None:
    calls = []

    def fake(prompt: str, seed: int, forbidden: set[str]) -> str:
        assert "guitar" in forbidden
        calls.append(seed)
        return "A guitar solo for dinner" if len(calls) == 1 else "Soft strings for a rainy day"

    rows = build([SOURCE], fake, tmp_path)
    assert build([SOURCE], fake, tmp_path) == rows
    assert len(calls) == 2
    validate(rows, [SOURCE])
    with pytest.raises(ValueError):
        validate(rows, [Source(2, "Jazz", ("soft",))])


def test_unlabeled_manual_query(tmp_path: Path) -> None:
    path = tmp_path / "cases.jsonl"
    path.write_text('{"query":"test","relevant_source_ids":[]}')
    with pytest.raises(ValueError):
        read_queries(path)
