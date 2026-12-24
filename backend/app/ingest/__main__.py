from app.ingest.clean import clean_tracks
from app.ingest.reader import SOURCE, read_tracks


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"Place the FMA metadata file at {SOURCE} and retry.")

    from app.db import SessionLocal
    from app.ingest.load import load_tracks
    from app.ingest.summary import catalog_summary

    tracks = clean_tracks(read_tracks())
    with SessionLocal.begin() as session:
        load_tracks(session, tracks)
        summary = catalog_summary(session)
    print(summary)


if __name__ == "__main__":
    main()
