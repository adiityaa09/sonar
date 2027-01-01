from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.api.mainstream import Song, Store, store
from app.search.discovery import pool, seeds, tags
from app.search.mainstream_rank import order

router = APIRouter()


class RequestBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)
    query: str = Field(min_length=1, max_length=240)
    country: Store = "IN"
    artist: str = Field(default="", max_length=100)


class Choice(Song):
    cues: list[str]
    catalog_rank: int


class Discovery(BaseModel):
    ranking: Literal["minilm-v1", "catalog", "empty"]
    songs: list[Choice]
    sources: list[str]
    partial: bool


@router.post("/discover")
def discover(body: RequestBody) -> Discovery:
    terms = [body.artist] if body.artist else seeds(body.query)
    groups = []
    sources = []
    failure = None
    for term in terms:
        try:
            rows = store.search(term, body.country)
        except HTTPException as exc:
            failure = exc
            if exc.status_code == 429:
                break
            continue
        if term != body.query or body.artist:
            rows = [s for s in rows if term.casefold() in s.artist.casefold()]
        groups.append(rows)
        sources.append(term)
    songs = pool(groups)
    if not songs and failure:
        raise failure
    ranking = "empty"
    indices = []
    if songs:
        try:
            indices = order(body.query, songs)
            ranking = "minilm-v1"
        except (OSError, RuntimeError, ValueError, ImportError, KeyError):
            indices = list(range(len(songs)))
            ranking = "catalog"
    return Discovery(
        ranking=ranking,
        sources=sources,
        partial=failure is not None,
        songs=[
            Choice(**songs[i].model_dump(), cues=tags(songs[i]), catalog_rank=i + 1)
            for i in indices
        ],
    )
