import numpy as np
import pytest

from app.search.embedder import Vectors, encode


class FakeEncoder:
    def __init__(self, output: Vectors) -> None:
        self.output = output

    def encode(self, sentences: list[str], **options: object) -> Vectors:
        assert options["normalize_embeddings"] is True
        return self.output


def test_encode_batch() -> None:
    vectors = np.eye(2, 384, dtype=np.float32)
    assert encode(FakeEncoder(vectors), ["a", "b"]) is vectors


@pytest.mark.parametrize(
    "width,value", [(383, 1), (384, 0), (384, 2), (384, np.nan), (384, np.inf)]
)
def test_invalid_vector(width: int, value: float) -> None:
    vectors = np.zeros((1, width), dtype=np.float32)
    vectors[0, 0] = value
    with pytest.raises(ValueError):
        encode(FakeEncoder(vectors), ["a"])
