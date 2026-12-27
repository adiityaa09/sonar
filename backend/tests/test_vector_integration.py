import pytest


@pytest.mark.integration
def test_cosine_order_and_holdout() -> None:
    from sqlalchemy import text

    from app.db import SessionLocal
    from app.models import Track
    from app.search.vector import nearest

    x = [1.0, 0.0] + [0.0] * 382
    y = [0.0, 1.0] + [0.0] * 382
    with SessionLocal() as session:
        session.execute(
            text(
                "CREATE TEMP TABLE tracks (LIKE public.tracks INCLUDING GENERATED)"
                " ON COMMIT DROP"
            )
        )
        for i, vector in enumerate([y, x, x, None], start=1):
            session.add(
                Track(
                    id=i,
                    source_id=i,
                    title="Song",
                    artist="Example",
                    genre="unknown",
                    duration=60,
                    license="",
                    split="test" if i == 3 else "train",
                    embedding=vector,
                )
            )
        session.flush()
        hits = nearest(session, x, 10)
        assert [hit.source_id for hit in hits] == [2, 1]
        assert [hit.score for hit in hits] == pytest.approx([1, 0])
        assert len(nearest(session, x, 1)) == 1
        assert [r.id for r in nearest(session, x, 10, split="test")] == [3]
