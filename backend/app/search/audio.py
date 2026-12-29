from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np

from app.search.checkpoint import load_checkpoint
from app.search.embedder import DIMENSIONS

ROOT = Path(__file__).resolve().parents[3] / "training/artifacts"
DEPTH = 100


class AcousticIndex:
    def __init__(self, ids, vectors):
        self.rows = {int(i): row for row, i in enumerate(ids)}
        if len(self.rows) != len(ids) or vectors.shape != (len(ids), DIMENSIONS):
            raise ValueError("Invalid audio index")
        if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4):
            raise ValueError("Invalid audio vectors")
        self.vectors = vectors

    def select(self, ids):
        try:
            return self.vectors[[self.rows[int(i)] for i in ids]]
        except KeyError as exc:
            raise ValueError("Audio coverage incomplete") from exc


def load_audio():
    with np.load(ROOT / "acoustic.npz", allow_pickle=False) as data:
        return AcousticIndex(data["ids"], data["vectors"])


def rerank(hits, query, index, weight):
    if not 0 < weight <= 1:
        raise ValueError("Invalid ranker weight")
    acoustic = index.select([hit.source_id for hit in hits]) @ np.asarray(query, np.float32)
    rescored = [
        hit.model_copy(update={"score": float(hit.score + weight * float(sim))})
        for hit, sim in zip(hits, acoustic, strict=True)
    ]
    return sorted(rescored, key=lambda hit: -hit.score)


_lock = Lock()


def audio_bundle():
    with _lock:
        return _cached_bundle()


@lru_cache(maxsize=1)
def _cached_bundle():
    weight = float((ROOT / "audio-weight.txt").read_text(encoding="ascii"))
    return load_checkpoint(ROOT / "minilm-v1"), load_audio(), weight
