import polars as pl

from realtime_recsys.analysis import failure_breakdown, length_group


def test_failure_breakdown_splits_hits_ranking_and_retrieval_misses():
    cases = pl.DataFrame({"position": [1, 10, 11, 300, None]}, schema={"position": pl.Int32})

    result = cases.select(kind=failure_breakdown("position"))["kind"].to_list()

    assert result == ["hit", "hit", "ranking miss", "ranking miss", "retrieval miss"]


def test_length_group_counts_distinct_products():
    cases = pl.DataFrame({"input_items": [[1], [1, 1, 2], [1, 2, 3], [1, 2, 3, 4, 4]]})

    result = cases.select(group=length_group("input_items"))["group"].to_list()

    assert result == ["1", "2", "3", "4+"]
