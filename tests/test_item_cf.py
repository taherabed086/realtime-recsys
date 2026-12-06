import polars as pl
from pytest import approx

from realtime_recsys.evaluate import evaluate
from realtime_recsys.item_cf import candidates, item_similarity, recommend, to_neighbors

# s1: products 1, 2, 1.  s2: 1, 2.  s3: 1, 3.
# sessions per product: 1 -> 3, 2 -> 2, 3 -> 1
EVENTS = pl.DataFrame(
    {
        "user_session": ["s1", "s1", "s1", "s2", "s2", "s3", "s3"],
        "product_id": [1, 2, 1, 1, 2, 1, 3],
    }
)


def scores(table):
    return {(a, b): score for a, b, score in table.iter_rows()}


def test_similarity_matches_hand_computed_values():
    result = scores(item_similarity(EVENTS))

    assert result == {
        (1, 2): approx(2 / (3 * 2) ** 0.5),
        (2, 1): approx(2 / (3 * 2) ** 0.5),
        (1, 3): approx(1 / (3 * 1) ** 0.5),
        (3, 1): approx(1 / (3 * 1) ** 0.5),
    }


def test_chunks_do_not_change_the_result():
    assert scores(item_similarity(EVENTS, n_chunks=3)) == scores(item_similarity(EVENTS))


def test_only_the_top_neighbors_of_the_asked_items_are_kept():
    result = item_similarity(EVENTS, items=[1], top_n=1)

    assert result.select("product_id", "other_id").rows() == [(1, 2)]


def test_scores_of_all_input_products_are_added():
    neighbors = {1: [(5, 0.4), (6, 0.3)], 2: [(6, 0.3)]}

    assert recommend([1, 2], neighbors, popular=[], k=2) == [6, 5]


def test_input_products_are_never_recommended_and_popular_fills_the_rest():
    neighbors = {1: [(2, 0.9), (5, 0.1)]}

    assert recommend([1, 2], neighbors, popular=[1, 5, 7, 8], k=3) == [5, 7, 8]


def test_neighbors_from_the_table_are_used():
    neighbors = to_neighbors(item_similarity(EVENTS))

    assert recommend([1], neighbors, popular=[], k=2) == [2, 3]


def test_candidates_come_only_from_similarity_and_may_be_short():
    neighbors = {1: [(2, 0.9), (5, 0.1)]}

    # only 5 is a real candidate (2 is in the input); nothing is added to reach k
    assert candidates([1, 2], neighbors, k=300) == [5]


def test_candidates_of_an_unknown_product_are_empty():
    assert candidates([42], {1: [(2, 0.9)]}) == []


def test_evaluate_gives_each_case_its_own_list():
    cases = pl.DataFrame({"input_items": [[1], [3]], "answer": [2, 9]})
    neighbors = to_neighbors(item_similarity(EVENTS))

    result = evaluate(cases, lambda items: recommend(items, neighbors, popular=[], k=2), k=2)

    # the first case is found at rank 1, the second is missed
    assert result == {"recall": 0.5, "ndcg": 0.5}
