from collections.abc import Sequence, Set
from math import log2
from statistics import fmean


def score(ranking: Sequence[int], relevant: Set[int]) -> dict[str, float]:
    """Score a single query using one-based ranks and binary relevance."""
    if not relevant:
        raise ValueError("A query needs at least one relevant source ID")
    if len(set(ranking)) != len(ranking):
        raise ValueError("Duplicate source IDs in a ranking")
    ranks = [i for i, item in enumerate(ranking, 1) if item in relevant]
    top = [rank for rank in ranks if rank <= 10]
    dcg = sum(1 / log2(rank + 1) for rank in top)
    ideal = sum(1 / log2(i + 2) for i in range(min(10, len(relevant))))
    return {
        "Recall@10": len(top) / len(relevant),
        "MRR": 1 / ranks[0] if ranks else 0.0,
        "nDCG@10": dcg / ideal,
    }


def aggregate(rows: Sequence[dict[str, float]]) -> dict[str, float]:
    if not rows:
        raise ValueError("No queries to evaluate")
    return {metric: fmean(row[metric] for row in rows) for metric in rows[0]}
