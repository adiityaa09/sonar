from sqlalchemy import text

from app.db import engine
from app.models import SEARCH_EXPRESSION, Track


def main() -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        # The generic array_to_string is STABLE. Joining text[] with a fixed space
        # is independent of session settings, as required for generated columns.
        connection.execute(
            text("""
            CREATE OR REPLACE FUNCTION sonar_join_tags(text[])
            RETURNS text LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
            AS $$ SELECT pg_catalog.array_to_string($1, ' ') $$
        """)
        )
        Track.metadata.create_all(connection)
        # create_all skips tables created by earlier versions.
        connection.execute(
            text("ALTER TABLE tracks ADD COLUMN IF NOT EXISTS embedding vector(384)")
        )
        connection.execute(
            text(
                "ALTER TABLE tracks ADD COLUMN IF NOT EXISTS search_vector tsvector "
                f"GENERATED ALWAYS AS ({SEARCH_EXPRESSION}) STORED NOT NULL"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS tracks_search_gin_idx "
                "ON tracks USING gin (search_vector)"
            )
        )


if __name__ == "__main__":
    main()
