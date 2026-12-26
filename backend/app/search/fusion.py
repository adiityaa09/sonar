from app.api.schemas import SearchHit

CANDIDATES = 50


def reciprocal_rank_fusion(
    keyword: list[SearchHit], vector: list[SearchHit], k: int
) -> list[SearchHit]:
    """Combine one-based ranks without mixing incompatible raw scores."""
    hits: dict[int, SearchHit] = {}
    scores: dict[int, float] = {}
    for ranking in (keyword, vector):
        seen: set[int] = set()
        for rank, hit in enumerate(ranking[:CANDIDATES], start=1):
            if hit.id in seen:
                continue
            seen.add(hit.id)
            hits[hit.id] = hit
            scores[hit.id] = scores.get(hit.id, 0.0) + 1 / (60 + rank)
    ordered = sorted(scores, key=lambda track_id: (-scores[track_id], track_id))
    return [hits[i].model_copy(update={"score": scores[i]}) for i in ordered[:k]]
