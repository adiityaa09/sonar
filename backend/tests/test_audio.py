import numpy as np
import pytest

from app.search.audio import AcousticIndex
from training.acoustics import project
from training.rank import choose


def test_projection_does_not_fit_held_out_rows():
    x = np.array([[1.0, 2.0], [2.0, 4.0], [5.0, 6.0]])
    fit = np.array([True, True, False])
    y = np.eye(2)
    vectors, *stats = project(x, fit, y)
    x[-1] = -100
    changed, *updated = project(x, fit, y)
    for before, after in zip(stats, updated, strict=True):
        np.testing.assert_allclose(before, after)
    np.testing.assert_allclose(vectors[:2], changed[:2])
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-6)


def test_index_uses_source_ids_and_rejects_bad_data():
    vectors = np.eye(2, 384)
    index = AcousticIndex([10, 20], vectors)
    np.testing.assert_array_equal(index.select([20, 10]), vectors[::-1])
    with pytest.raises(ValueError):
        index.select([30])
    with pytest.raises(ValueError):
        AcousticIndex([10, 10], vectors)
    with pytest.raises(ValueError):
        AcousticIndex([10, 20], vectors * 0)


def test_validation_prefers_smallest_weight_at_best_ndcg():
    weight, metrics = choose(
        [(2, np.array([1, 2]), np.array([0.54, 0.5]), np.array([0.0, 1.0]))]
    )
    assert weight == 0.05
    assert metrics[weight]["nDCG@10"] > metrics[0]["nDCG@10"]
