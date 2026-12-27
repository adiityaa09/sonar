from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import SearchHit
from app.models import Track
from app.search.fields import HIT_FIELDS


def keyword_search(
    session: Session, query: str, k: int, *, split: Literal["train", "test"] = "train"
) -> list[SearchHit]:
    terms = func.websearch_to_tsquery("simple", query)
    rank = func.ts_rank(Track.search_vector, terms).label("score")
    stmt = (
        select(*HIT_FIELDS, rank)
        .where(Track.split == split, Track.search_vector.bool_op("@@")(terms))
        .order_by(rank.desc(), Track.id)
        .limit(k)
    )
    return [SearchHit.model_validate(row) for row in session.execute(stmt).mappings()]
