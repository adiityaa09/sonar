import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError


@pytest.mark.integration
def test_database_schema() -> None:
    # Keep settings and engine imports out of offline test collection.
    from app.db import engine

    with engine.connect() as connection:
        assert connection.scalar(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
        column = connection.execute(
            text("""
            SELECT format_type(atttypid, atttypmod), attnotnull
            FROM pg_attribute
            WHERE attrelid = 'tracks'::regclass AND attname = 'embedding'
        """)
        ).one()
        assert tuple(column) == ("vector(384)", False)
        schema = inspect(connection)
        assert schema.get_pk_constraint("tracks")["constrained_columns"] == ["id"]
        assert any(
            key["column_names"] == ["source_id"]
            for key in schema.get_unique_constraints("tracks")
        )


@pytest.mark.integration
def test_track_round_trip_and_split_constraint() -> None:
    from app.db import SessionLocal
    from app.models import Track

    # Closing the session rolls back both the insert and the attempted update.
    with SessionLocal() as session:
        track = Track(
            source_id=-1,
            title="Sample",
            artist="Example",
            genre="rock",
            tags=["live", "guitar"],
            duration=90,
            license="CC0",
            split="train",
        )
        session.add(track)
        session.flush()
        session.refresh(track)
        assert track.tags == ["live", "guitar"]
        assert track.album is None
        with pytest.raises(IntegrityError) as error:
            session.execute(
                text("UPDATE tracks SET split = 'other' WHERE id = :id"), {"id": track.id}
            )
        assert error.value.orig.diag.constraint_name == "ck_tracks_split"
