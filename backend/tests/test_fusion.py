import pytest

from app.api.schemas import SearchHit
from app.search.fusion import reciprocal_rank_fusion


def hit(i: int) -> SearchHit:
    return SearchHit(
        id=i,
        source_id=i,
        title="Example",
        artist="Artist",
        album=None,
        genre="Rock",
        tags=[],
        duration=1,
        license="",
        score=0.99,
    )


def test_two_lists_and_one_based_ranks() -> None:
    a, b, c = hit(1), hit(2), hit(3)
    result = reciprocal_rank_fusion([a, b], [b, c], 10)
    assert [r.id for r in result] == [2, 1, 3]
    assert [r.score for r in result] == pytest.approx([1 / 62 + 1 / 61, 1 / 61, 1 / 62])
    assert b.score == 0.99


def test_equal_scores_break_ties_by_id_before_limit() -> None:
    assert reciprocal_rank_fusion([hit(3)], [hit(2)], 1)[0].id == 2


def test_empty_and_repeated_candidates() -> None:
    assert reciprocal_rank_fusion([], [], 10) == []
    result = reciprocal_rank_fusion([], [hit(7), hit(7)], 10)
    assert len(result) == 1 and result[0].score == pytest.approx(1 / 61)


def test_only_first_fifty_from_each_ranking_count() -> None:
    result = reciprocal_rank_fusion([hit(i) for i in range(1, 52)], [hit(51)], 100)
    assert len(result) == 51
    assert next(r.score for r in result if r.id == 50) == pytest.approx(1 / 110)
    assert next(r.score for r in result if r.id == 51) == pytest.approx(1 / 61)
