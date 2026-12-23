from sqlalchemy import text

from app.db import engine
from app.models import Track


def main() -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Track.metadata.create_all(connection)


if __name__ == "__main__":
    main()
