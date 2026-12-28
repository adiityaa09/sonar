from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from app.ingest.split import split_for
from app.search.embedder import DIMENSIONS, Vectors
from training.data import development


@dataclass
class Catalog:
    ids: NDArray[np.int64]
    vectors: Vectors
    artists: list[str]
    dev: NDArray[np.bool_]


def load_catalog() -> Catalog:
    from sqlalchemy import text

    from app.db import engine

    ids = []
    artists = []
    with engine.connect() as db:
        total = db.scalar(text("SELECT count(*) FROM tracks WHERE split='train'"))
        embeddings = np.empty((total, DIMENSIONS), dtype=np.float32)
        # Stream blocks to bound memory on a CPU laptop. Never fetch the test catalog.
        rows = db.execution_options(yield_per=256).execute(
            text("""
            SELECT source_id, artist, CAST(embedding AS real[]) FROM tracks
            WHERE split='train' ORDER BY source_id
        """)
        )
        for i, (source, artist, vector) in enumerate(rows):
            if split_for(source) != "train" or vector is None:
                raise ValueError("Unexpected split or missing embedding")
            ids.append(source)
            artists.append(artist.strip().casefold())
            embeddings[i] = vector

    if len(ids) != total or not np.allclose(np.linalg.norm(embeddings, axis=1), 1, atol=1e-4):
        raise ValueError("Incomplete or unnormalized training corpus")
    return Catalog(
        np.asarray(ids, dtype=np.int64),
        embeddings,
        artists,
        np.array([development(a) for a in artists]),
    )
