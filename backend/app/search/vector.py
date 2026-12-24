from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.schemas import SearchHit
from app.models import Track


def nearest(session: Session, vector: list[float], k: int) -> list[SearchHit]:
    distance = Track.embedding.cosine_distance(vector)
    # HNSW applies the split filter after scanning. Continue until k matches are found.
    session.execute(text("SET LOCAL hnsw.iterative_scan = 'strict_order'"))
    stmt = (
        select(
            Track.id,
            Track.source_id,
            Track.title,
            Track.artist,
            Track.album,
            Track.genre,
            Track.tags,
            Track.duration,
            Track.license,
            (1 - distance).label("score"),
        )
        .where(Track.split == "train", Track.embedding.is_not(None))
        .order_by(distance)
        .limit(k)
    )
    return [SearchHit.model_validate(row) for row in session.execute(stmt).mappings()]
