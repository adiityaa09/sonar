"""Use the trained query tower with its original frozen document encoder."""

from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np

from app.api.mainstream import Song
from app.search.checkpoint import load_checkpoint
from app.search.discovery import tags
from app.search.document import build_document
from app.search.embedder import Encoder, encode, get_encoder

CHECKPOINT = Path(__file__).resolve().parents[3] / "training/artifacts/minilm-v1"
_lock = Lock()


@lru_cache(maxsize=1)
def encoders():
    return load_checkpoint(CHECKPOINT), get_encoder()


def rank(
    query: str,
    songs: list[Song],
    query_model: Encoder,
    documents: Encoder,
    *,
    use_tags: bool = True,
) -> list[int]:
    if not songs:
        return []
    texts = [
        build_document(s.title, s.artist, s.genre or "unknown", tags(s) if use_tags else [])
        for s in songs
    ]
    vector = encode(query_model, [query])[0]
    scores = encode(documents, texts) @ vector
    return np.argsort(-scores, kind="stable").tolist()


def order(query: str, songs: list[Song]) -> list[int]:
    # Bound CPU usage and prevent simultaneous cold starts on a laptop.
    with _lock:
        return rank(query, songs, *encoders())
