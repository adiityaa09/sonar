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


SearchMode = Literal["vector", "keyword", "hybrid"]


class SearchResponse(BaseModel):
    query: str
    mode: SearchMode
    results: list[SearchHit]
