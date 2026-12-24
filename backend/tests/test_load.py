import pandas as pd
import pytest
from sqlalchemy import text


@pytest.mark.integration
def test_repeat_import() -> None:
    from app.db import SessionLocal
    from app.ingest.load import load_tracks
    from app.ingest.summary import catalog_summary

    with SessionLocal() as session:
        # Shadow the real catalog for this transaction, including its unique index.
        session.execute(
            text("CREATE TEMP TABLE tracks (LIKE public.tracks INCLUDING ALL) ON COMMIT DROP")
        )
        assert "With tags: 0.0%" in catalog_summary(session)
        tracks = pd.DataFrame(
            {
                "id": range(1, 1002),
                "source_id": range(1, 1002),
                "title": [f"Track {i}" for i in range(1001)],
                "artist": "Example",
                "genre": ["rock"] * 1000 + ["pop"],
                "tags": [["live"]] * 1000 + [[]],
                "duration": 180,
                "license": "CC0",
                "split": ["train"] * 800 + ["test"] * 201,
            }
        )
        load_tracks(session, tracks)
        load_tracks(session, tracks)
        assert catalog_summary(session) == (
            "Tracks: 1001 | train: 800 | test: 201\n"
            "With tags: 99.9%\n"
            "Top genres: rock (1000), pop (1)"
        )
