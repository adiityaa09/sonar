from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Track


def catalog_summary(session: Session) -> str:
    total, train, test, tagged = session.execute(
        select(
            func.count(Track.id),
            func.count().filter(Track.split == "train"),
            func.count().filter(Track.split == "test"),
            func.count().filter(func.cardinality(Track.tags) > 0),
        )
    ).one()
    genres = session.execute(
        select(Track.genre, func.count())
        .group_by(Track.genre)
        .order_by(func.count().desc(), Track.genre)
        .limit(10)
    )
    top = ", ".join(f"{genre} ({count})" for genre, count in genres)
    return (
        f"Tracks: {total} | train: {train} | test: {test}\n"
        f"With tags: {tagged / total if total else 0:.1%}\n"
        f"Top genres: {top or 'none'}"
    )
