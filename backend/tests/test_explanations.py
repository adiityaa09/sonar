import asyncio
import json
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

from app.api.schemas import SearchHit
from app.api.search import keyword_dependency
from app.llm.client import LLMSettings, LocalLLM
from app.main import app


def tracks(query: str, k: int) -> list[SearchHit]:
    return [
        SearchHit(
            id=i,
            source_id=i,
            title=f"Track {i}",
            artist="Duo",
            album=None,
            genre="Jazz",
            tags=["live"],
            duration=10,
            license="",
            score=1 / i,
        )
        for i in range(1, 4)
    ]


def test_explanations_isolate_model_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = LocalLLM(LLMSettings.model_construct(llm_api_key=SecretStr("test")), tmp_path)

    def fake(payload: dict) -> str:
        data = json.loads(payload["messages"][1]["content"])
        if data["title"] == "Track 1":
            raise httpx.ReadTimeout("private details")
        tags = ["live"] if data["title"] == "Track 2" else ["fake"]
        return json.dumps(
            {"explanation": "Live Jazz", "cited_genre": "Jazz", "cited_tags": tags}
        )

    monkeypatch.setattr(model, "_request", fake)
    monkeypatch.setitem(app.dependency_overrides, keyword_dependency, lambda: tracks)

    async def run() -> None:
        async with app.router.lifespan_context(app):
            monkeypatch.setattr(app.state.explanations, "model", lambda: model)
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as c:
                path = "/search?q=jazz&mode=keyword"
                plain = (await c.get(path)).json()["results"]
                data = (await c.get(path + "&explain=true")).json()
                assert "private details" not in str(data)
                hits = data["results"]
                assert [hit["explanation_source"] for hit in hits] == [
                    "fallback",
                    "model",
                    "fallback",
                ]
                for before, after in zip(plain, hits, strict=True):
                    assert "explanation" not in before
                    assert before.items() <= after.items()
                    assert after["cited_genre"] == "Jazz" and after["cited_tags"] == ["live"]

    asyncio.run(run())


def test_rate_limit_is_scoped_and_expires(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [0.0]
    monkeypatch.setattr("app.api.limit.monotonic", lambda: clock[0])
    monkeypatch.setitem(app.dependency_overrides, keyword_dependency, lambda: lambda q, k: [])

    async def run() -> None:
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as c:
                path = "/search?q=jazz&mode=keyword"
                for _ in range(5):
                    assert (await c.get(path + "&explain=true")).status_code == 200
                blocked = await c.get(path + "&explain=true")
                assert blocked.status_code == 429 and blocked.headers["retry-after"] == "60"
                assert (await c.get(path)).status_code == 200
                app.state.explanation_limit.check("other-peer")
                clock[0] = 60
                assert (await c.get(path + "&explain=true")).status_code == 200

    asyncio.run(run())
