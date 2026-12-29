import asyncio

import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient, Response

from app.api.schemas import SearchHit
from app.api.search import encoder_dependency, keyword_dependency, retriever_dependency
from app.main import app
from app.search.embedder import Vectors


class FakeEncoder:
    def encode(self, sentences: list[str], **kwargs: object) -> Vectors:
        assert sentences == ["quiet piano"]
        return np.eye(1, 384, dtype=np.float32)


def lookup(vector: list[float], k: int) -> list[SearchHit]:
    assert len(vector) == 384 and vector[0] == 1
    assert k == 1
    return [
        SearchHit(
            id=1,
            source_id=2,
            title="Sky",
            artist="Duo",
            album=None,
            genre="unknown",
            tags=[],
            duration=90,
            license="",
            score=0.75,
        )
    ]


def request(**params: str) -> Response:
    async def fetch() -> Response:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            return await c.get("/search", params=params)

    return asyncio.run(fetch())


@pytest.fixture(autouse=True)
def fake_services(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected_keyword(query: str, k: int) -> None:
        pytest.fail("vector mode must skip keyword retrieval")

    monkeypatch.setitem(
        app.dependency_overrides, keyword_dependency, lambda: unexpected_keyword
    )
    monkeypatch.setitem(app.dependency_overrides, encoder_dependency, lambda: FakeEncoder)
    monkeypatch.setitem(app.dependency_overrides, retriever_dependency, lambda: lookup)


def test_vector_search() -> None:
    response = request(q=" quiet piano ", k="1", mode="vector")
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "quiet piano" and data["mode"] == "vector"
    assert data["results"][0]["score"] == 0.75
    assert "embedding" not in data["results"][0]


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"q": " "},
        {"q": "x", "k": "0"},
        {"q": "x", "k": "101"},
        {"q": "x", "mode": "invalid"},
        {"q": "a" * 1001},
    ],
)
def test_invalid_request(params: dict[str, str]) -> None:
    assert request(**params).status_code == 422


def test_catalog_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(app.dependency_overrides, retriever_dependency, lambda: lambda v, k: [])
    assert request(q="quiet piano").status_code == 503


def test_unavailable_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable() -> None:
        raise OSError("private details")

    monkeypatch.setitem(app.dependency_overrides, encoder_dependency, lambda: unavailable)
    response = request(q="quiet piano")
    assert response.status_code == 503 and "private details" not in response.text


def test_default_limit_and_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    def default_lookup(vector: list[float], k: int) -> list[SearchHit]:
        assert k == 10
        return lookup(vector, 1)

    monkeypatch.setitem(app.dependency_overrides, retriever_dependency, lambda: default_lookup)
    response = request(q="quiet piano")
    assert response.status_code == 200
    assert response.json()["mode"] == "vector"


def test_invalid_input_never_loads_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden() -> None:
        pytest.fail("validation must precede a model download")

    monkeypatch.setitem(app.dependency_overrides, encoder_dependency, lambda: forbidden)
    assert request(q="   ").status_code == 422


def test_keyword_no_match_skips_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden() -> None:
        pytest.fail("keyword mode must skip the encoder")

    def no_matches(query: str, k: int) -> list[SearchHit]:
        assert query == "missing" and k == 3
        return []

    monkeypatch.setitem(app.dependency_overrides, encoder_dependency, lambda: forbidden)
    monkeypatch.setitem(app.dependency_overrides, keyword_dependency, lambda: no_matches)
    response = request(q=" missing ", mode="keyword", k="3")
    assert response.status_code == 200
    assert response.json() == {"query": "missing", "mode": "keyword", "results": []}


@pytest.mark.parametrize("overlap", [True, False])
def test_hybrid_candidate_depth(monkeypatch: pytest.MonkeyPatch, overlap: bool) -> None:
    def lexical(query: str, k: int) -> list[SearchHit]:
        assert k == 50 and query == "quiet piano"
        return lookup([1.0] + [0.0] * 383, 1) if overlap else []

    def semantic(vector: list[float], k: int) -> list[SearchHit]:
        assert k == 50
        return lookup(vector, 1)

    monkeypatch.setitem(app.dependency_overrides, keyword_dependency, lambda: lexical)
    monkeypatch.setitem(app.dependency_overrides, retriever_dependency, lambda: semantic)
    response = request(q="quiet piano", mode="hybrid", k="1")
    assert response.status_code == 200
    assert response.json()["mode"] == "hybrid"
    hits = response.json()["results"]
    assert len(hits) == 1
    assert hits[0]["score"] == pytest.approx((2 if overlap else 1) / 61)


def test_audio_reranks_before_truncation(monkeypatch):
    from app.search.audio import AcousticIndex

    def candidates(vector, k):
        assert k == 100
        hit = lookup(vector, 1)[0]
        return [hit, hit.model_copy(update={"id": 2, "source_id": 3, "score": 0.70})]

    index = AcousticIndex([3, 2], np.eye(2, 384))
    monkeypatch.setattr("app.api.search.audio_bundle", lambda: (FakeEncoder(), index, 0.1))
    monkeypatch.setitem(app.dependency_overrides, retriever_dependency, lambda: candidates)
    response = request(q="quiet piano", k="1", mode="audio")
    assert response.status_code == 200
    assert [h["source_id"] for h in response.json()["results"]] == [3]


def test_missing_audio_artifacts(monkeypatch):
    def missing():
        raise FileNotFoundError("private path")

    monkeypatch.setattr("app.api.search.audio_bundle", missing)
    response = request(q="quiet piano", mode="audio")
    assert response.status_code == 503
    assert "private" not in response.text
