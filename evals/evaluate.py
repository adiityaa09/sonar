from collections.abc import Sequence

from sqlalchemy import text

from app.search.audio import AcousticIndex, rerank
from app.search.embedder import Encoder, encode, get_encoder
from app.search.fusion import reciprocal_rank_fusion
from evals.metrics import aggregate, score
from evals.queries import Query

DEPTH = 100
MODES = ("keyword", "vector", "hybrid")


def evaluate(
    cases: Sequence[Query],
    *,
    encoder: Encoder | None = None,
    audio: tuple[AcousticIndex, float] | None = None,
) -> dict:
    from app.db import SessionLocal
    from app.search.keyword import keyword_search
    from app.search.vector import nearest

    with SessionLocal() as db:
        rows = db.execute(
            text("""
            SELECT source_id, embedding IS NOT NULL AND search_vector IS NOT NULL
            FROM tracks WHERE split='test'
        """)
        ).all()
    allowed = {item for item, ready in rows if ready}
    if len(allowed) != len(rows) or not allowed:
        raise ValueError("Incomplete held-out index")
    if not cases or any(not set(case.relevant_source_ids) <= allowed for case in cases):
        raise ValueError("All judgments must refer to held-out source IDs")

    vectors = encode(
        encoder if encoder is not None else get_encoder(), [case.query for case in cases]
    )
    modes = (*MODES, "audio") if audio else MODES
    scores: dict[str, list[dict[str, float]]] = {mode: [] for mode in modes}
    for case, vector in zip(cases, vectors, strict=True):
        with SessionLocal() as db:
            lexical = keyword_search(db, case.query, DEPTH, split="test")
            dense = nearest(db, vector.tolist(), DEPTH, split="test")
        rankings = {
            "keyword": lexical,
            "vector": dense,
            "hybrid": reciprocal_rank_fusion(lexical, dense, DEPTH),
        }
        if audio:
            rankings["audio"] = rerank(dense, vector, *audio)
        for mode, hits in rankings.items():
            ids = [hit.source_id for hit in hits]
            if not set(ids) <= allowed:
                raise ValueError("Training result in evaluation")
            scores[mode].append(score(ids, set(case.relevant_source_ids)))
    return {
        "queries": len(cases),
        "corpus_size": len(allowed),
        "metrics": {mode: aggregate(scores[mode]) for mode in modes},
        "queries_with_top_10_hit": {
            mode: sum(s["Recall@10"] > 0 for s in scores[mode]) for mode in modes
        },
    }
