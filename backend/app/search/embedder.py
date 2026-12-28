import os
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIMENSIONS = 384
Vectors = NDArray[np.float32]


class Encoder(Protocol):
    def encode(
        self,
        sentences: list[str],
        *,
        batch_size: int,
        normalize_embeddings: bool,
        convert_to_numpy: bool,
        show_progress_bar: bool,
    ) -> Vectors: ...


def encode(encoder: Encoder, texts: list[str]) -> Vectors:
    vectors = encoder.encode(
        texts,
        batch_size=64,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    if vectors.shape != (len(texts), DIMENSIONS) or not np.isfinite(vectors).all():
        raise ValueError("Expected one finite 384-dimensional vector per document")
    if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4):
        raise ValueError("Expected unit-length embeddings")
    return vectors


_load_lock = Lock()


def get_encoder() -> Encoder:
    # Concurrent cold requests can otherwise load multiple copies before caching.
    with _load_lock:
        return _load_encoder()


@lru_cache(maxsize=1)
def _load_encoder() -> Encoder:
    return new_encoder()


def new_encoder() -> Encoder:
    """Construct an independent model so training never mutates the cached encoder."""
    # Set cache paths before importing the Hub or Transformers.
    home = Path(os.environ.setdefault("HF_HOME", r"D:\hf_cache"))
    os.environ["HF_HUB_CACHE"] = str(home / "hub")
    os.environ["HF_XET_CACHE"] = str(home / "xet")
    os.environ.setdefault("TORCH_HOME", r"D:\torch_cache")
    from huggingface_hub import snapshot_download
    from sentence_transformers import SentenceTransformer

    files = [
        "config.json",
        "modules.json",
        "1_Pooling/config.json",
        "model.safetensors",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "vocab.txt",
        "sentence_bert_config.json",
        "config_sentence_transformers.json",
    ]
    path = home / "hub" / ("models--" + MODEL.replace("/", "--")) / "snapshots" / REVISION
    if not all((path / name).is_file() for name in files):
        path = Path(
            snapshot_download(
                repo_id=MODEL,
                revision=REVISION,
                cache_dir=str(home / "hub"),
                allow_patterns=files,
            )
        )
    return SentenceTransformer(str(path), device="cpu", local_files_only=True)
