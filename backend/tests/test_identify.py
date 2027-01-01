import pytest
from fastapi import HTTPException

from app.api.identify import Fragment, combine, identify, regions, store
from app.api.mainstream import Song


def song(i):
    return Song(
        id=i, title=f"Track {i}", artist="Band", album="", url="https://music.apple.com"
    )


def test_shared_recording_beats_isolated_candidates():
    first, second, shared = map(song, range(1, 4))
    results = combine([[first, shared], [second, shared.model_copy(update={"id": 10})]])
    assert results == [shared, first, second]


@pytest.mark.parametrize(
    ("text", "country"),
    [
        ("नमस्ते", "IN"),
        ("안녕하세요", "KR"),
        ("こんにちは", "JP"),
        ("您好世界", "TW"),
        ("مرحبا", "AE"),
    ],
)
def test_auto_region(text, country):
    assert regions(text, "auto") == [country, "US"]
    assert regions(text, "BR") == ["BR"]


def test_no_local_fallback(monkeypatch):
    calls = []

    def lookup(term, country):
        calls.append((term, country))
        return []

    monkeypatch.setattr(store, "search", lookup)
    response = identify(Fragment(words="  invented  line\n here "))
    assert response.songs == []
    assert calls == [("invented line here", "IN"), ("invented line here", "US")]


def test_partial_outage(monkeypatch):
    def lookup(term, country):
        if country == "IN":
            raise HTTPException(503)
        return [song(1)]

    monkeypatch.setattr(store, "search", lookup)
    response = identify(Fragment(words="invented line"))
    assert response.partial and response.searched == ["US"] and response.songs == [song(1)]


def test_quota_propagates(monkeypatch):
    def limited(*args):
        raise HTTPException(429, headers={"Retry-After": "30"})

    monkeypatch.setattr(store, "search", limited)
    with pytest.raises(HTTPException) as error:
        identify(Fragment(words="invented line"))
    assert error.value.status_code == 429 and error.value.headers["Retry-After"] == "30"


@pytest.mark.parametrize(("words", "region"), [("!!!", "IN"), ("sample", "invalid")])
def test_invalid_input(words, region):
    with pytest.raises(HTTPException) as error:
        identify(Fragment(words=words, region=region))
    assert error.value.status_code == 422
