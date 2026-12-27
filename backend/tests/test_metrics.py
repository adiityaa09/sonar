from math import log2

import pytest

from evals.metrics import aggregate, score


def test_multiple_labels() -> None:
    result = score([7, 3, 8], {7, 8, 9})
    assert result["Recall@10"] == pytest.approx(2 / 3)
    assert result["MRR"] == 1
    assert result["nDCG@10"] == pytest.approx(1.5 / (1 + 1 / log2(3) + 0.5))


def test_cutoff_and_reciprocal_rank() -> None:
    ranking = list(range(1, 12))
    assert score(ranking, {11}) == {"Recall@10": 0, "MRR": 1 / 11, "nDCG@10": 0}
    assert score(ranking, {10})["nDCG@10"] == pytest.approx(1 / log2(11))
    assert score(ranking, set(ranking))["nDCG@10"] == 1


def test_average_includes_misses() -> None:
    assert aggregate([score([2, 1], {1}), score([], {2})]) == pytest.approx(
        {"Recall@10": 0.5, "MRR": 0.25, "nDCG@10": 0.5 / log2(3)}
    )


def test_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        score([], set())
    with pytest.raises(ValueError):
        score([1, 1], {1})
    with pytest.raises(ValueError):
        aggregate([])
