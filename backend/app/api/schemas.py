from typing import Literal

from pydantic import BaseModel


class SearchHit(BaseModel):
    id: int
    source_id: int
    title: str
    artist: str
    album: str | None
    genre: str
    tags: list[str]
    duration: int
    license: str
    score: float


class SearchResponse(BaseModel):
    query: str
    mode: Literal["vector"]
    results: list[SearchHit]
