import numpy as np
from numpy.typing import NDArray

from app.search.embedder import Vectors
from evals.metrics import aggregate, score
from training.catalog import Catalog


def top_indices(scores: Vectors, depth: int) -> NDArray[np.int64]:
    # Stable ordering keeps tied similarities in ascending source-ID order.
    return np.argsort(-scores, kind="stable")[:depth]


def mine(
    catalog: Catalog, queries: Vectors, positives: list[int], count: int = 3
) -> NDArray[np.int64]:
    """Return row indices, excluding dev, labeled positives and same-artist tracks."""
    eligible = ~catalog.dev.copy()
    eligible[positives] = False
    negatives = []
    for start in range(0, len(queries), 32):
        block = queries[start : start + 32] @ catalog.vectors.T
        for offset, scores in enumerate(block):
            artist = catalog.artists[positives[start + offset]]
            scores[~eligible] = -np.inf
            # Skip the closest four to reduce false negatives from very similar songs.
            candidates = []
            for i in top_indices(scores, len(scores)):
                if not np.isfinite(scores[i]):
                    break
                if catalog.artists[i] != artist:
                    candidates.append(i)
                if len(candidates) == count + 4:
                    break
            if len(candidates) < count + 4:
                raise ValueError("Insufficient distinct negative candidates")
            negatives.append(candidates[4:])
    return np.asarray(negatives, dtype=np.int64)


def validation(catalog: Catalog, queries: Vectors, labels: list[int]) -> dict[str, float]:
    ids = catalog.ids[catalog.dev]
    if not set(labels) <= set(ids.tolist()):
        raise ValueError("Validation labels outside the development partition")
    similarities = queries @ catalog.vectors[catalog.dev].T
    return aggregate(
        [
            score(ids[top_indices(row, 100)].tolist(), {target})
            for row, target in zip(similarities, labels, strict=True)
        ]
    )
