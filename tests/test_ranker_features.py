from datetime import datetime
import math

import polars as pl
from pytest import approx

from realtime_recsys.item_cf import candidates
from realtime_recsys.ranker_features import (
    ALL_FEATURES,
    CF_FEATURES,
    PRODUCT_FEATURES,
    features_for_visitor,
    keep_cases_with_answer,
    product_stats,
    ranker_rows,
)

# Input products A=1, B=2, C=3 (C is the last). Candidates Y=10, X=11, Z=12.
# Values are exact in binary (0.5, 0.25, 0.125), so the sums are exact.
NEIGHBORS = {
    1: [(11, 0.5), (10, 0.25)],  # A: X, Y
    2: [(11, 0.25)],  # B: X
    3: [(10, 0.5), (12, 0.125)],  # C: Y, Z
}
# Product features of Y and X; Z is unknown.
PRODUCTS = {
    10: (4.0, 0.5, 0.25, 0.1875, 300.0),
    11: (2.0, 0.25, 0.0, 0.125, 15.0),
}


def test_features_match_hand_computed_values():
    result = features_for_visitor([1, 2, 3], NEIGHBORS, PRODUCTS)

    # Y = 0.25 + 0.5 and X = 0.5 + 0.25 tie at 0.75; the smaller id (Y) comes first.
    assert {name: result[name] for name in ["candidate", *CF_FEATURES]} == {
        "candidate": [10, 11, 12],
        "cf_rank": [1, 2, 3],
        "cf_score": [0.75, 0.75, 0.125],
        "cf_max": [0.5, 0.5, 0.125],
        "cf_last": [0.5, 0.0, 0.125],  # X is not a neighbor of C
        "cf_count": [2, 2, 1],
    }


def test_product_features_come_from_the_product_table():
    result = features_for_visitor([1, 2, 3], NEIGHBORS, PRODUCTS)

    assert result["views_per_day"][:2] == [4.0, 2.0]
    assert result["price"][:2] == [300.0, 15.0]
    # Z is not in the product table, so all its product features are NaN
    assert all(math.isnan(result[name][2]) for name in PRODUCT_FEATURES)


def test_order_is_the_order_of_candidates():
    neighbors = {1: [(5, 0.3), (6, 0.9), (7, 0.1)], 2: [(7, 0.95), (1, 0.4)]}

    result = features_for_visitor([1, 2], neighbors, {}, k=2)

    assert result["candidate"] == candidates([1, 2], neighbors, k=2)
    assert result["cf_rank"] == [1, 2]


def test_unknown_input_gives_no_candidates():
    result = features_for_visitor([99], NEIGHBORS, PRODUCTS)

    assert all(values == [] for values in result.values())


def test_product_stats_are_daily_rates():
    day1, day2 = datetime(2019, 10, 1, 12), datetime(2019, 10, 2, 12)
    events = pl.DataFrame(
        {
            "event_time": [day1, day1, day1, day2, day2, day1],
            "event_type": ["view", "view", "cart", "view", "purchase", "cart"],
            "product_id": [1, 1, 1, 1, 1, 2],
            "price": [10.0, 10.0, 12.0, 12.0, 12.0, 5.0],
        }
    )

    stats = product_stats(events)

    # 2 days. Product 1: 3 views, 1 cart, 1 purchase, median price 12.
    assert stats[1] == approx((1.5, 0.5, 0.5, 2 / 3, 12.0))
    # Product 2: a cart without any view, so cart_rate is NaN.
    views, carts, purchases, cart_rate, price = stats[2]
    assert (views, carts, purchases, price) == (0.0, 0.5, 0.0, 5.0)
    assert math.isnan(cart_rate)


def test_rows_of_all_cases_with_labels():
    cases = pl.DataFrame({"input_items": [[1, 2, 3], [2]], "answer": [11, 50]})

    rows = ranker_rows(cases, NEIGHBORS, PRODUCTS)

    assert rows.columns == ["case", "candidate", *ALL_FEATURES, "label"]
    assert rows["case"].to_list() == [0, 0, 0, 1]
    assert rows["candidate"].to_list() == [10, 11, 12, 11]
    assert rows["label"].to_list() == [0, 1, 0, 0]
    assert rows["cf_score"].to_list() == approx([0.75, 0.75, 0.125, 0.25])
    assert rows["price"].to_list()[:2] == [300.0, 15.0]


def test_only_cases_with_the_answer_are_kept_for_training():
    cases = pl.DataFrame({"input_items": [[1, 2, 3], [2]], "answer": [11, 50]})

    rows = keep_cases_with_answer(ranker_rows(cases, NEIGHBORS, PRODUCTS))

    # case 1 (answer 50) has no correct candidate, so it is dropped
    assert rows["case"].to_list() == [0, 0, 0]


def test_no_cases_give_an_empty_table():
    cases = pl.DataFrame({"input_items": [[99]], "answer": [1]})

    rows = ranker_rows(cases, NEIGHBORS, PRODUCTS)

    assert rows.height == 0
    assert rows.columns == ["case", "candidate", *ALL_FEATURES, "label"]
