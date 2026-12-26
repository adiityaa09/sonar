from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError

from app.api.schemas import SearchHit, SearchMode, SearchResponse
from app.search.embedder import Encoder, encode, get_encoder
from app.search.fusion import CANDIDATES, reciprocal_rank_fusion

router = APIRouter()
Retriever = Callable[[list[float], int], list[SearchHit]]


KeywordRetriever = Callable[[str, int], list[SearchHit]]


def keyword_retrieve(query: str, k: int) -> list[SearchHit]:
    from app.db import SessionLocal
    from app.search.keyword import keyword_search

    with SessionLocal() as session:
        return keyword_search(session, query, k)


def keyword_dependency() -> KeywordRetriever:
    return keyword_retrieve


def encoder_dependency() -> Callable[[], Encoder]:
    # Resolve the model only after FastAPI has accepted the query.
    return get_encoder


def retrieve(vector: list[float], k: int) -> list[SearchHit]:
    from app.db import SessionLocal
    from app.search.vector import nearest

    with SessionLocal() as session:
        return nearest(session, vector, k)


def retriever_dependency() -> Retriever:
    return retrieve


@router.get("/search")
def search(
    q: Annotated[str, Query(min_length=1, max_length=1000, pattern=r"\S")],
    encoder: Annotated[Callable[[], Encoder], Depends(encoder_dependency)],
    lookup: Annotated[Retriever, Depends(retriever_dependency)],
    keywords: Annotated[KeywordRetriever, Depends(keyword_dependency)],
    k: Annotated[int, Query(ge=1, le=100)] = 10,
    mode: SearchMode = "vector",
) -> SearchResponse:
    query = q.strip()
    limit = CANDIDATES if mode == "hybrid" else k
    try:
        lexical = keywords(query, limit) if mode != "vector" else []
        if mode == "keyword":
            return SearchResponse(query=query, mode=mode, results=lexical)
        try:
            model = encoder()
        except Exception as exc:
            raise HTTPException(503, "Embedding model unavailable") from exc
        vector = encode(model, [query])[0].tolist()
        semantic = lookup(vector, limit)
    except (SQLAlchemyError, RuntimeError, ValueError, OSError) as exc:
        raise HTTPException(503, "Search unavailable") from exc
    if not semantic:
        raise HTTPException(503, "No searchable embeddings available")
    hits = reciprocal_rank_fusion(lexical, semantic, k) if mode == "hybrid" else semantic
    return SearchResponse(query=query, mode=mode, results=hits)
