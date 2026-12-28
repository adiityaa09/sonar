import json
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

from app.api.schemas import SearchHit
from app.llm.client import LLMSettings, LocalLLM

HIT = SearchHit(
    id=1,
    source_id=2,
    title="Sample",
    artist="Duo",
    genre="Jazz",
    tags=["live"],
    license="",
    duration=45,
    score=0.5,
    album=None,
)


def client(tmp_path: Path) -> LocalLLM:
    return LocalLLM(LLMSettings.model_construct(llm_api_key=SecretStr("test")), tmp_path)


def test_missing_key() -> None:
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        LocalLLM(LLMSettings.model_construct(llm_api_key=None))


def test_cache_and_retries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def reply(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ReadTimeout("timeout")
        if len(calls) == 2:
            return httpx.Response(503)
        content = json.dumps(
            {"explanation": "Listed as Jazz.", "cited_genre": "Jazz", "cited_tags": []}
        )
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr("app.llm.client.time.sleep", lambda delay: None)
    with httpx.Client(base_url="http://local", transport=httpx.MockTransport(reply)) as http:
        model = client(tmp_path)
        monkeypatch.setattr(model, "_client", lambda: http)
        first = model.explain("relax", HIT)
        assert len(calls) == 3
        assert calls[0].extensions["timeout"]["read"] == 20
        assert client(tmp_path).explain("relax", HIT) == first
        assert len(calls) == 3
        model.explain("dance", HIT)
        assert len(calls) == 4
        assert len(list(tmp_path.glob("*.json"))) == 2


@pytest.mark.parametrize(
    "invalid",
    [
        "bad json",
        json.dumps({"explanation": "Invented", "cited_genre": "Jazz", "cited_tags": ["fake"]}),
    ],
)
def test_no_cache_for_invalid_answers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, invalid: str
) -> None:
    model = client(tmp_path)
    monkeypatch.setattr(model, "_request", lambda payload: invalid)
    with pytest.raises(ValueError):
        model.explain("piano", HIT)
    assert not list(tmp_path.iterdir())
