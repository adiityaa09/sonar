import pytest
from fastapi import HTTPException

from app.api.identify import Fragment, identify, regions, store
from app.api.mainstream import Song
from app.search.fragments import clean, corrected, variants


def match():
    return Song(id=1, title="Example", artist="Band", album="", url="https://music.apple.com")


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("je suis dans mon jardin", "FR"),
        ("una casa con las ventanas", "ES"),
        ("ich sehe das licht", "DE"),
        ("uma noite com meu amigo", "BR"),
        ("नया घर", "IN"),
        ("ਤੁਹਾਡਾ ਘਰ", "IN"),
    ],
)
def test_routing(text, code):
    assert regions(text, "auto")[0] == code
    assert regions(text, "CA") == ["CA"]


def test_normalization():
    assert clean("  Hello…\nＷorld！ ") == "Hello World"
    assert clean("موسيقى، هادئة") == "موسيقى هادئة"


def test_spelling_and_indic_alternatives():
    assert corrected("the soudn of summer", "en") == "the sound of summer"
    assert corrected("the souund of summer", "en") == "the sound of summer"
    assert ("spelling", "tum nahi ho") in list(variants("tm nhi ho"))
    assert ("transliteration", "mera nam") in list(variants("मेरा नाम"))


def test_original_only_preserves_query(monkeypatch):
    calls = []
    monkeypatch.setattr(
        store, "search", lambda text, country: calls.append((text, country)) or []
    )
    result = identify(Fragment(words="the souund of summer", region="US", fuzzy=False))
    assert calls == [("the souund of summer", "US")]
    assert result.methods == ["original"]


def test_bounded_recovery(monkeypatch):
    calls = []

    def search(text, country):
        calls.append((text, country))
        return [match()] if text == "one two three" else []

    monkeypatch.setattr(store, "search", search)
    result = identify(Fragment(words="one two three four five six"))
    assert result.songs == [match()]
    assert len(set(calls)) == len(calls) == 4
    assert result.methods == ["original", "opening", "ending"]


def test_agreed_leader_skips_short_fragments(monkeypatch):
    monkeypatch.setattr(store, "search", lambda *_: [match()])
    result = identify(Fragment(words="one two three four five six"))
    assert result.methods == ["original"]


def test_quota_after_success_keeps_results(monkeypatch):
    calls = []

    def lookup(text, country):
        calls.append(text)
        if len(calls) > 1:
            raise HTTPException(429)
        return [match()]

    monkeypatch.setattr(store, "search", lookup)
    result = identify(Fragment(words="one two three four five six", region="IN"))
    assert result.partial and result.songs == [match()]
    assert len(calls) == 2
