from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError

from app.api.schemas import SearchHit, SearchResponse
from app.search.embedder import Encoder, encode, get_encoder

router = APIRouter()
Retriever = Callable[[list[float], int], list[SearchHit]]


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
    k: Annotated[int, Query(ge=1, le=100)] = 10,
    mode: Literal["vector"] = "vector",
) -> SearchResponse:
    query = q.strip()
    try:
        model = encoder()
    except Exception as exc:
        raise HTTPException(503, "Embedding model unavailable") from exc
    try:
        vector = encode(model, [query])[0].tolist()
        hits = lookup(vector, k)
    except (SQLAlchemyError, RuntimeError, ValueError, OSError) as exc:
        raise HTTPException(503, "Vector search unavailable") from exc
    if not hits:
        raise HTTPException(503, "No searchable tracks available")
    return SearchResponse(query=query, mode=mode, results=hits)
