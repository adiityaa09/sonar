from pathlib import Path

import pandas as pd

SOURCE = Path(__file__).resolve().parents[3] / "data/raw/tracks.csv"
FIELDS = {
    ("track", "title"): "title",
    ("artist", "name"): "artist",
    ("album", "title"): "album",
    ("track", "genre_top"): "genre",
    ("track", "tags"): "tags",
    ("track", "duration"): "duration",
    ("track", "license"): "license",
}


def read_tracks(path: Path = SOURCE) -> pd.DataFrame:
    # Preserve literal titles like "NA" instead of treating them as missing.
    raw = pd.read_csv(path, header=[0, 1], index_col=0, keep_default_na=False, low_memory=False)
    if not all(key in raw.columns for key in FIELDS):
        raise ValueError("Expected the two-row FMA tracks.csv header.")
    tracks = raw.loc[:, list(FIELDS)].copy()
    tracks.columns = list(FIELDS.values())
    return tracks.rename_axis("source_id").reset_index()
