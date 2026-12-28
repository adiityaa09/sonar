import json
from functools import lru_cache
from pathlib import Path
from threading import Lock

from app.search.embedder import DIMENSIONS, REVISION, Encoder, get_encoder


def verify_checkpoint(path: Path) -> dict:
    report = json.loads((path / "training.json").read_text(encoding="utf-8"))
    if report.get("base_revision") != REVISION or not (path / "model.safetensors").is_file():
        raise ValueError("Expected a completed Sonar checkpoint for this document index")
    return report


def load_checkpoint(path: Path) -> Encoder:
    verify_checkpoint(path)
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(str(path.resolve()), device="cpu", local_files_only=True)
    if model.get_embedding_dimension() != DIMENSIONS:
        raise ValueError("Query encoder must match the document vectors")
    return model


_lock = Lock()


def query_encoder() -> Encoder:
    with _lock:
        return _configured_encoder()


@lru_cache(maxsize=1)
def _configured_encoder() -> Encoder:
    """Only API queries may opt into the candidate. Ingestion always uses the base model."""
    import os

    path = os.environ.get("SONAR_QUERY_MODEL")
    return load_checkpoint(Path(path)) if path else get_encoder()
