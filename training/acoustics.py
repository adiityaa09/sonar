"""Project FMA acoustic descriptors onto the frozen document embedding space."""

from pathlib import Path

import numpy as np
import pandas as pd

from training.catalog import load_catalog
from training.data import ARTIFACTS

FEATURES = Path(__file__).resolve().parents[1] / "data/raw/fma_metadata/features.csv"
PROJECTION = ARTIFACTS / "acoustic.npz"


def project(features, fit, targets):
    if not fit.any() or fit.sum() != len(targets):
        raise ValueError("Missing fitting examples")
    # Derive all preprocessing statistics from fitting artists only.
    mean = features[fit].mean(axis=0, dtype=np.float64)
    scale = features[fit].std(axis=0, dtype=np.float64)
    x = np.clip((features - mean) / np.maximum(scale, 1e-6), -5, 5)
    train = x[fit]
    gram = train.T @ train + 0.01 * len(train) * np.eye(x.shape[1])
    weights = np.linalg.solve(gram, train.T @ (targets - targets.mean(axis=0)))
    vectors = x @ weights
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms < 1e-9).any():
        raise ValueError("Invalid projected embeddings")
    return (vectors / norms).astype(np.float32), mean, scale, weights


def main():
    catalog = load_catalog()
    frame = pd.read_csv(FEATURES, header=[0, 1, 2], index_col=0, dtype=np.float32)
    if frame.shape[1] != 518 or not frame.index.is_unique:
        raise ValueError("Expected 518 FMA descriptors and unique IDs")
    ids = frame.index.to_numpy(dtype=np.int64)
    valid = np.isfinite(frame.values).all(axis=1)
    ids = ids[valid]
    rows = pd.Index(catalog.ids).get_indexer(ids)
    fit = (rows >= 0) & ~catalog.dev[rows]
    if fit.sum() != (~catalog.dev).sum():
        raise ValueError("Incomplete fitting audio coverage")
    vectors, mean, scale, weights = project(
        frame.values[valid], fit, catalog.vectors[rows[fit]]
    )
    ARTIFACTS.mkdir(exist_ok=True)
    np.savez(PROJECTION, ids=ids, vectors=vectors, mean=mean, scale=scale, weights=weights)
    print(f"Fitted on {fit.sum()} tracks, projected {len(ids)}, excluded {(~valid).sum()}")


if __name__ == "__main__":
    main()
