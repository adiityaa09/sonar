from pathlib import Path

import pandas as pd
import pytest

from app.ingest.clean import clean_tracks
from app.ingest.reader import read_tracks
from app.ingest.split import split_for
from app.ingest.tags import parse_tags


@pytest.mark.parametrize("value", [None, float("nan"), "bad", "{}", "['x'", "open('file')"])
def test_bad_tags(value: object) -> None:
    assert parse_tags(value) == []


def test_tags() -> None:
    assert parse_tags("[' INDIE ', 1, 'Rock', '  ']") == ["indie", "rock"]


def test_split() -> None:
    assert split_for(1) == "test"
    assert split_for(2) == "train"
    assert 1700 < sum(split_for(i) == "test" for i in range(10000)) < 2300


def test_clean_tracks() -> None:
    frame = pd.DataFrame(
        {
            "source_id": [8, 2, 3, 4, 1],
            "title": ["Song", " Song ", None, "Tune", "Song"],
            "artist": ["A", "A", "A", " ", "B"],
            "album": [None] * 5,
            "duration": [90] * 5,
            "genre": ["rock", None, "", "", "pop"],
            "tags": ["[' ROCK ']"] * 5,
            "license": ["CC0"] * 5,
        }
    )
    result = clean_tracks(frame)
    pd.testing.assert_frame_equal(result, clean_tracks(frame.iloc[::-1]))
    assert result.source_id.tolist() == [1, 2]
    assert result.split.tolist() == ["test", "train"]
    assert result.genre.tolist() == ["pop", "unknown"]
    assert result.iloc[1].tags == ["rock"]
    assert result.iloc[1].license == "CC0"
    assert result.iloc[1].album is None


def test_csv_mapping(tmp_path: Path) -> None:
    path = tmp_path / "tracks.csv"
    path.write_text(
        ",album,artist,track,track,track,track,track,album\n"
        ",title,name,title,genre_top,tags,duration,license,tags\n"
        "track_id,,,,,,,,\n"
        "7,Demo,Artist,NA,Rock,['live'],80,CC0,[]\n",
        encoding="utf-8",
    )
    row = clean_tracks(read_tracks(path)).iloc[0]
    assert (row.source_id, row.title, row.album, row.tags) == (7, "NA", "Demo", ["live"])
