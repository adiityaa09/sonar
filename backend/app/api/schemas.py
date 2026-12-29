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


class ExplainedHit(SearchHit):
    explanation: str
    cited_genre: str
    cited_tags: list[str]
    explanation_source: Literal["model", "fallback"]


SearchMode = Literal["vector", "keyword", "hybrid", "audio"]


class SearchResponse(BaseModel):
    query: str
    mode: SearchMode
    results: list[SearchHit | ExplainedHit]
