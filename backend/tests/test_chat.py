from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.api.chat import Context, Turn, respond
from app.api.schemas import SearchHit
from app.llm.plan import Plan


@pytest.fixture
def library(monkeypatch):
    tracks = [
        SearchHit(
            id=i,
            source_id=i + 100,
            title=f"Track {i}",
            artist="Trio",
            album=None,
            genre="Jazz",
            tags=["piano"],
            duration=90,
            license="",
            score=0.8,
        )
        for i in range(1, 13)
    ]
    calls = []

    def search(query):
        calls.append(query)
        return tracks

    monkeypatch.setattr("app.api.chat.catalog", search)
    return calls


def service(action, query):
    return SimpleNamespace(
        model=lambda: SimpleNamespace(
            plan=lambda previous, message: Plan(action=action, query=query)
        )
    )


def test_refine_and_more(library):
    first = respond(Turn(message="jazz"), service("search", "jazz"))
    second = respond(
        Turn(message="softer", context=first.context), service("refine", "soft jazz")
    )
    third = respond(Turn(message="show more", context=second.context), None)
    assert library == ["jazz", "soft jazz", "soft jazz"]
    assert len(set(third.context.seen)) == 12
    assert len(third.results) == 2
    assert not respond(Turn(message="more", context=third.context), None).results


def test_reference_uses_latest_page(library):
    ctx = Context(query="jazz", seen=[101, 102, 103, 104], count=2)
    why = respond(Turn(message="Why #2?", context=ctx), None)
    assert "Track 4" in why.reply and "piano" in why.reply
    assert why.context == ctx
    similar = respond(Turn(message="more like #1", context=ctx), None)
    assert library[-1] == "Jazz piano"
    assert similar.results[0].source_id == 105


def test_forged_reference_cannot_create_track(library):
    ctx = Context(query="jazz", seen=[999], count=1)
    answer = respond(Turn(message="why #1", context=ctx), None)
    assert not answer.results and "no longer" in answer.reply


@pytest.mark.parametrize("message", ["why #0", "more like 9", "more"])
def test_commands_without_context(library, message):
    assert not respond(Turn(message=message), None).results
    assert not library


def test_fallback_retains_context(library):
    ctx = Context(query="jazz", seen=[101], count=1)
    answer = respond(Turn(message="calm", context=ctx), None)
    assert answer.source == "fallback"
    assert library == ["jazz calm"]


@pytest.mark.parametrize("bad", ["", "  ", "x" * 241])
def test_reject_invalid_message(bad):
    with pytest.raises(ValidationError):
        Turn(message=bad)


def test_reject_extra_model_fields():
    with pytest.raises(ValidationError):
        Plan.model_validate({"action": "search", "query": "music", "track": "invented"})
