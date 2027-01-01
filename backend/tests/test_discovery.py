import numpy as np
import pytest
from fastapi import HTTPException

from app.api import discover
from app.api.mainstream import Song
from app.search.discovery import pool, seeds, tags
from app.search.mainstream_rank import rank


def track(i, artist="Example"):
    return Song(
        id=i, title=f"Track {i}", artist=artist, album="", url="https://music.apple.com"
    )


def test_rank_uses_separate_encoders():
    class Encoder:
        def __init__(self, axis):
            self.axis = axis

        def encode(self, texts, **kwargs):
            return np.eye(384, dtype=np.float32)[self.axis : self.axis + len(texts)]

    assert rank("query", [track(1), track(2)], Encoder(1), Encoder(0)) == [1, 0]


def test_artist_and_genre_seeds():
    assert seeds("sad Hindi piano") == ["Arijit Singh", "Shreya Ghoshal"]
    assert seeds("late night jazz") == ["late night jazz"]
    assert seeds("Diljit Dosanjh Punjabi party") == ["Diljit Dosanjh"]


def test_tags_require_matching_artist():
    song = track(1).model_copy(update={"title": 'Kesariya (From "Film")'})
    assert not tags(song)
    assert "romantic" in tags(song.model_copy(update={"artist": "Pritam & Arijit Singh"}))


def test_pool_interleaves_without_duplicate_releases():
    assert pool([[track(1), track(3)], [track(2), track(1)]]) == [track(1), track(2), track(3)]


def test_artist_filter_and_original_positions(monkeypatch):
    monkeypatch.setattr(
        discover.store, "search", lambda *_: [track(1), track(2, "Other"), track(3)]
    )
    monkeypatch.setattr(discover, "order", lambda *_: [1, 0])
    result = discover.discover(discover.RequestBody(query="mellow", artist="Example"))
    assert result.ranking == "minilm-v1"
    assert [(s.id, s.catalog_rank) for s in result.songs] == [(3, 2), (1, 1)]


def test_model_failure_is_visible(monkeypatch):
    def unavailable(*args):
        raise FileNotFoundError()

    monkeypatch.setattr(discover, "order", unavailable)
    monkeypatch.setattr(discover.store, "search", lambda *_: [track(1)])
    assert discover.discover(discover.RequestBody(query="music")).ranking == "catalog"


def test_outage_is_not_an_fma_search(monkeypatch):
    def offline(*args):
        raise HTTPException(503)

    monkeypatch.setattr(discover.store, "search", offline)
    with pytest.raises(HTTPException) as exc:
        discover.discover(discover.RequestBody(query="music"))
    assert exc.value.status_code == 503
