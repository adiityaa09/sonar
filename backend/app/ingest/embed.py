from time import perf_counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Track
from app.search.document import build_document
from app.search.embedder import Encoder, encode, get_encoder


def embed_batch(
    session: Session, encoder: Encoder, after: int, size: int = 256
) -> tuple[int, int]:
    # Keyset pagination skips committed rows without scanning a growing offset.
    tracks = session.scalars(
        select(Track)
        .where(Track.id > after, Track.embedding.is_(None))
        .order_by(Track.id)
        .limit(size)
    ).all()
    if not tracks:
        return after, 0
    documents = [build_document(t.title, t.artist, t.genre, t.tags) for t in tracks]
    vectors = encode(encoder, documents)
    for track, vector in zip(tracks, vectors, strict=True):
        track.embedding = vector.tolist()
    return tracks[-1].id, len(tracks)


def main() -> None:
    with SessionLocal() as session:
        pending = session.scalar(
            select(func.count()).select_from(Track).where(Track.embedding.is_(None))
        )
    print(f"Pending: {pending}", flush=True)
    if not pending:
        return
    encoder = get_encoder()
    start = perf_counter()
    cursor = completed = 0
    while True:
        # A failed batch rolls back independently. NULL is the durable checkpoint.
        with SessionLocal.begin() as session:
            cursor, count = embed_batch(session, encoder, cursor)
        if not count:
            break
        completed += count
        if completed % 4096 == 0 or completed == pending:
            print(
                f"Embedded {completed}/{pending} in {perf_counter() - start:.1f}s", flush=True
            )


if __name__ == "__main__":
    main()
