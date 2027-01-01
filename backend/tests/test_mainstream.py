import httpx
import pytest
from fastapi import HTTPException

from app.api.mainstream import Storefront, parse


def row(**extra):
    return (
        dict(
            kind="song",
            trackId=1,
            trackName="Sample",
            artistName="Band",
            primaryGenreName="Pop",
            trackViewUrl="https://music.apple.com/in/album/sample",
            previewUrl="unused",
        )
        | extra
    )


def test_safe_metadata_only():
    songs = parse(
        [
            None,
            row(kind="podcast"),
            row(trackViewUrl="https://music.apple.com.evil.org"),
            row(trackViewUrl="javascript:alert(1)"),
            row(trackName=" "),
            row(),
            row(trackId=2, trackName="sample"),
        ]
    )
    assert len(songs) == 1
    assert songs[0].genre == "Pop"
    assert set(songs[0].model_dump()) == {"id", "artist", "title", "album", "genre", "url"}


def test_cache_is_scoped_to_store(monkeypatch):
    calls = []

    def get(url, params, timeout):
        calls.append(params["country"])
        assert params["entity"] == "song"
        return httpx.Response(200, json={"results": [row()]}, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", get)
    store = Storefront()
    for country in ["IN", "IN", "US"]:
        assert store.search("Band", country)[0].artist == "Band"
    assert calls == ["IN", "US"]


@pytest.mark.parametrize(("status", "expected"), [(429, 429), (500, 503), (200, 503)])
def test_catalog_errors(monkeypatch, status, expected):
    def get(url, **kwargs):
        return httpx.Response(status, json={}, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", get)
    with pytest.raises(HTTPException) as error:
        Storefront().search("music", "IN")
    assert error.value.status_code == expected
