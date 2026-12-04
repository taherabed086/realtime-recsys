import numpy as np
import polars as pl

from realtime_recsys.als import build_interactions, visitor_recommender


def make_events(rows):
    return pl.DataFrame(
        {
            "user_session": [r[0] for r in rows],
            "event_type": [r[1] for r in rows],
            "product_id": [r[2] for r in rows],
        }
    )


def test_cells_hold_the_sum_of_event_weights():
    events = make_events(
        [
            ("s1", "view", 10),
            ("s1", "view", 10),
            ("s1", "cart", 20),
            ("s2", "purchase", 20),
        ]
    )

    matrix, product_ids = build_interactions(events)

    # rows: s1, s2. columns: products 10, 20.
    assert matrix.toarray().tolist() == [[2, 3], [0, 5]]
    assert product_ids.tolist() == [10, 20]


def test_same_session_and_product_with_all_three_events_adds_up():
    events = make_events([("s1", "view", 7), ("s1", "cart", 7), ("s1", "purchase", 7)])

    matrix, _ = build_interactions(events)

    assert matrix.toarray().tolist() == [[1 + 3 + 5]]


def test_sessions_without_a_name_are_dropped():
    events = pl.DataFrame(
        {"user_session": ["s1", None], "event_type": ["view", "view"], "product_id": [1, 2]}
    )

    matrix, product_ids = build_interactions(events)

    assert matrix.shape == (1, 1)
    assert product_ids.tolist() == [1]


def test_custom_weights_are_used():
    events = make_events([("s1", "view", 1), ("s1", "purchase", 2)])

    matrix, _ = build_interactions(events, weights={"view": 1, "cart": 1, "purchase": 1})

    assert matrix.toarray().tolist() == [[1, 1]]


def test_visitor_is_placed_at_the_mean_of_his_products():
    # products 10 and 20 point the same way, 30 is at a right angle, 40 is opposite.
    vectors = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [-1.0, 0.0]])
    recommend_for = visitor_recommender(vectors, np.array([10, 20, 30, 40]), popular=[], k=3)

    assert recommend_for([10]) == [20, 30, 40]


def test_unknown_products_are_ignored_and_popular_fills_the_rest():
    vectors = np.array([[1.0, 0.0], [0.0, 1.0]])
    recommend_for = visitor_recommender(vectors, np.array([10, 20]), popular=[99, 10, 20, 77], k=3)

    # nothing is known about 555, so the answer is the popular list without the input
    assert recommend_for([555]) == [99, 10, 20]
    # 10 is known: 20 comes from the model, then 99 and 77 from the popular list
    assert recommend_for([10]) == [20, 99, 77]


def test_cells_are_clipped_at_max_weight():
    events = make_events([("s1", "view", 1)] * 20)

    clipped, _ = build_interactions(events)
    unclipped, _ = build_interactions(events, max_weight=None)

    assert clipped.toarray().tolist() == [[9]]
    assert unclipped.toarray().tolist() == [[20]]
