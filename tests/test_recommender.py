import numpy as np
import polars as pl

from realtime_recsys.ranker import top_k_per_case
from realtime_recsys.ranker_features import ranker_rows
from realtime_recsys.recommender import Recommender

# Input products 1, 2, 3; candidates 10, 11, 12 (see test_ranker_features.py).
NEIGHBORS = {1: [(11, 0.5), (10, 0.25)], 2: [(11, 0.25)], 3: [(10, 0.5), (12, 0.125)]}
POPULAR = [11, 1, 50, 51, 52]


class ScoreIsFirstFeature:
    """A stand-in model: the score of a row is its first feature."""

    def predict(self, matrix):
        return np.asarray(matrix[:, 0], dtype=float)


def recommender(features):
    return Recommender(ScoreIsFirstFeature(), NEIGHBORS, {}, {}, POPULAR, features)


def test_ranked_by_model_score_then_filled_with_popular():
    # score = cf_last: 10 -> 0.5, 12 -> 0.125, 11 -> 0.0
    result = recommender(["cf_last"]).recommend([1, 2, 3], k=5)

    assert [r["product_id"] for r in result] == [10, 12, 11, 50, 51]
    assert [r["source"] for r in result] == ["ranker"] * 3 + ["popular"] * 2
    assert result[0]["score"] == 0.5 and result[3]["score"] is None


def test_ties_go_to_the_smaller_product_id():
    # score = cf_max: 10 and 11 tie at 0.5
    result = recommender(["cf_max"]).recommend([1, 2, 3], k=3)

    assert [r["product_id"] for r in result] == [10, 11, 12]


def test_same_top_k_as_the_evaluation():
    cases = pl.DataFrame({"input_items": [[1, 2, 3], [3], [2, 1]], "answer": [10, 12, 11]})
    rows = ranker_rows(cases, NEIGHBORS, {})
    expected = top_k_per_case(rows, rows["cf_score"].to_numpy(), k=2)

    model = recommender(["cf_score"])
    for case, items in enumerate(cases["input_items"].to_list()):
        actual = [r["product_id"] for r in model.recommend(items, k=2) if r["source"] == "ranker"]
        assert actual == expected[case]


def test_new_visitor_gets_popular_products():
    result = recommender(["cf_last"]).recommend([], k=3)

    assert [r["product_id"] for r in result] == [11, 1, 50]
    assert all(r["source"] == "popular" for r in result)


def test_products_without_neighbors_get_popular_without_seen_ones():
    # 1 is seen, so it is skipped in the popular list
    result = recommender(["cf_last"]).recommend([99, 1], k=4)

    assert [r["product_id"] for r in result] == [11, 10, 50, 51]
    assert [r["source"] for r in result] == ["ranker", "ranker", "popular", "popular"]
