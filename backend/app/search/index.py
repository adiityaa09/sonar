from sqlalchemy import text

from app.db import engine


def main() -> None:
    with engine.begin() as connection:
        total, ready = connection.execute(
            text("SELECT count(*),count(embedding) FROM tracks")
        ).one()
        if not total or total != ready:
            raise SystemExit(f"Run app.ingest.embed first ({ready}/{total} ready)")
        connection.execute(
            text("""
            CREATE INDEX IF NOT EXISTS tracks_embedding_hnsw_idx
            ON tracks USING hnsw (embedding vector_cosine_ops)
        """)
        )
        connection.execute(text("ANALYZE tracks"))
    print(f"Cosine HNSW index ready for {ready} tracks")


if __name__ == "__main__":
    main()
