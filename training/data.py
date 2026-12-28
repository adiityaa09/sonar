import hashlib
from pathlib import Path

from app.ingest.split import split_for
from evals.sampling import Source

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
PAIRS = ARTIFACTS / "pairs.jsonl"
FIT_COUNT = 512
DEV_COUNT = 128


def development(artist: str) -> bool:
    # Every track from the same normalized artist belongs to the same partition.
    key = "sonar-dev-v1/" + artist.strip().casefold()
    return int(hashlib.sha256(key.encode()).hexdigest(), 16) % 5 == 0


def select_sources(
    rows: list[tuple[Source, str]], fit: int = FIT_COUNT, dev: int = DEV_COUNT
) -> list[Source]:
    def order(row: tuple[Source, str]) -> bytes:
        return hashlib.sha256(f"pairs-v1/{row[0].source_id}".encode()).digest()

    groups: dict[bool, list[Source]] = {False: [], True: []}
    seen_artists: set[str] = set()
    seen_prompts: set[tuple[str, tuple[str, ...]]] = set()
    for source, artist in sorted(rows, key=order):
        if split_for(source.source_id) != "train":
            raise ValueError("Held-out source cannot enter training")
        name = artist.strip().casefold()
        signature = (source.genre, tuple(sorted(source.tags[:12])))
        if name in seen_artists or signature in seen_prompts:
            continue
        if not source.tags or source.genre == "unknown":
            continue
        is_dev = development(name)
        if len(groups[is_dev]) >= (dev if is_dev else fit):
            continue
        groups[is_dev].append(source)
        seen_artists.add(name)
        seen_prompts.add(signature)
    if len(groups[False]) != fit or len(groups[True]) != dev:
        raise ValueError("Insufficient distinct training examples")
    return groups[False] + groups[True]


def training_sources() -> list[Source]:
    from sqlalchemy import text

    from app.db import engine

    with engine.connect() as db:
        rows = db.execute(
            text("""
            SELECT source_id,genre,tags,artist FROM tracks
            WHERE split='train' AND genre <> 'unknown' AND cardinality(tags)>0
        """)
        )
        return select_sources([(Source(i, g, tuple(t)), artist) for i, g, t, artist in rows])
