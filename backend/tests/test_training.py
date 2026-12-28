import numpy as np
import pytest

from app.ingest.split import split_for
from evals.sampling import Source
from training.catalog import Catalog
from training.data import development, select_sources
from training.mining import mine, validation


def test_artist_partition_and_stable_sampling() -> None:
    ids = [i for i in range(1, 100) if split_for(i) == "train"]
    rows = [(Source(i, "rock", (str(i),)), f"Artist {i}") for i in ids]
    chosen = select_sources(rows, 3, 2)
    assert chosen == select_sources(rows[::-1], 3, 2)
    assert [development(f"Artist {s.source_id}") for s in chosen] == [False] * 3 + [True] * 2
    assert development(" Artist 1 ") == development("artist 1")
    with pytest.raises(ValueError, match="Held-out"):
        select_sources(rows + [(Source(1, "rock", ("live",)), "A")], 3, 2)


def test_no_repeated_artists_or_metadata() -> None:
    rows = [(Source(i, "rock", ("guitar",)), str(i)) for i in range(2, 8)]
    with pytest.raises(ValueError, match="Insufficient"):
        select_sources(rows, 2, 0)
    with pytest.raises(ValueError, match="Insufficient"):
        select_sources([(Source(i, "rock", (str(i),)), "same") for i in range(2, 8)], 2, 0)


def test_mining_and_validation() -> None:
    catalog = Catalog(
        np.arange(12),
        np.arange(12, dtype=np.float32).reshape(-1, 1),
        [str(i) for i in range(9)] + ["a", "a", "b"],
        np.array([False] * 11 + [True]),
    )
    query = np.array([[1]], dtype=np.float32)
    # 11 is dev, 10 positive, 9 same artist. Skip ranks 8,7,6,5.
    assert mine(catalog, query, [10]).tolist() == [[4, 3, 2]]
    assert validation(catalog, query, [11])["Recall@10"] == 1
    with pytest.raises(ValueError):
        validation(catalog, query, [9])
    with pytest.raises(ValueError):
        mine(catalog, query, [10], count=8)
