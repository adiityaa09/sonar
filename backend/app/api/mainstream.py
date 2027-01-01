"""Metadata-only storefront search, isolated from the local FMA index."""

from hashlib import sha256
from threading import Lock
from time import monotonic
from typing import Annotated, Literal
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.api.limit import ExplanationLimit

router = APIRouter()
Store = Literal["IN", "US"]


class Song(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True)
    id: int = Field(gt=0)
    title: str = Field(min_length=1)
    artist: str = Field(min_length=1)
    album: str
    genre: str = ""
    url: str


def parse(rows: list) -> list[Song]:
    results = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or row.get("kind") != "song":
            continue
        try:
            song = Song(
                id=row.get("trackId"),
                title=row.get("trackName"),
                artist=row.get("artistName"),
                genre=row.get("primaryGenreName") or "",
                album=row.get("collectionName", ""),
                url=row.get("trackViewUrl"),
            )
            url = urlsplit(song.url)
        except (ValidationError, ValueError):
            continue
        if url.scheme != "https" or url.netloc not in {"music.apple.com", "itunes.apple.com"}:
            continue
        key = (song.title.casefold(), song.artist.casefold())
        if key not in seen:
            results.append(song)
            seen.add(key)
    return results[:15]


class Storefront:
    def __init__(self):
        self.lock = Lock()
        self.cache = {}
        self.limit = ExplanationLimit(16)

    def search(self, term: str, country: str):
        key = (country, sha256(term.casefold().encode()).digest())
        with self.lock:
            now = monotonic()
            self.cache = {k: v for k, v in self.cache.items() if v[0] > now}
            if key in self.cache:
                return self.cache[key][1]
            self.limit.check("storefront")
        try:
            response = httpx.get(
                "https://itunes.apple.com/search",
                params={
                    "term": term,
                    "country": country,
                    "media": "music",
                    "entity": "song",
                    "limit": 25,
                },
                timeout=8,
            )
            if response.status_code == 429:
                raise HTTPException(429, "Catalog busy", headers={"Retry-After": "60"})
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict) or not isinstance(body.get("results"), list):
                raise ValueError("Invalid storefront response")
            songs = parse(body["results"])
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(503, "Mainstream catalog unavailable") from exc
        with self.lock:
            self.cache[key] = (monotonic() + 300, songs)
        return songs


store = Storefront()


@router.get("/mainstream")
def mainstream(
    q: Annotated[str, Query(min_length=1, max_length=120, pattern=r"\S")], country: Store = "IN"
) -> list[Song]:
    return store.search(" ".join(q.split()), country)
