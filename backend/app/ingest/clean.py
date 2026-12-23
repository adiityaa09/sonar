import pandas as pd

from app.ingest.split import split_for
from app.ingest.tags import parse_tags


def clean_tracks(raw: pd.DataFrame) -> pd.DataFrame:
    tracks = raw.copy()
    for field in ("title", "artist", "genre", "album", "license"):
        tracks[field] = tracks[field].fillna("").astype(str).str.strip()
    tracks = tracks.loc[tracks.title.ne("") & tracks.artist.ne("")].copy()
    tracks["source_id"] = tracks.source_id.astype("int64")
    # Keep the same representative even if the CSV order changes.
    tracks = tracks.sort_values("source_id").drop_duplicates(["title", "artist"])
    tracks["album"] = tracks.album.astype(object).replace("", None)
    tracks["genre"] = tracks.genre.replace("", "unknown")
    tracks["tags"] = tracks.tags.map(parse_tags)
    tracks["duration"] = tracks.duration.astype("int64")
    tracks["split"] = tracks.source_id.map(split_for)
    return tracks.reset_index(drop=True)
