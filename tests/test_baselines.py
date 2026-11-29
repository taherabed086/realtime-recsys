import polars as pl

from realtime_recsys.baselines import popular_items


def make_events(rows):
    return pl.DataFrame(
        {
            "event_type": [r[0] for r in rows],
            "product_id": [r[1] for r in rows],
        }
    )


def test_counting_only_carts_and_purchases_prefers_the_product_that_is_bought():
    # A: 3 views, 1 cart.  B: 1 view, 2 carts/purchases.
    events = make_events(
        [
            ("view", "A"),
            ("view", "A"),
            ("view", "A"),
            ("cart", "A"),
            ("view", "B"),
            ("cart", "B"),
            ("purchase", "B"),
        ]
    )

    assert popular_items(events, ["cart", "purchase"], k=2) == ["B", "A"]


def test_counting_all_events_prefers_the_product_that_is_viewed():
    events = make_events(
        [
            ("view", "A"),
            ("view", "A"),
            ("view", "A"),
            ("cart", "A"),
            ("view", "B"),
            ("cart", "B"),
            ("purchase", "B"),
        ]
    )

    assert popular_items(events, ["view", "cart", "purchase"], k=2) == ["A", "B"]


def test_only_the_top_k_are_returned():
    events = make_events([("cart", 1), ("cart", 1), ("cart", 2), ("cart", 3)])

    assert popular_items(events, ["cart"], k=1) == [1]


def test_fewer_products_than_k_returns_all_of_them():
    events = make_events([("cart", 1), ("cart", 2)])

    assert popular_items(events, ["cart"], k=10) == [1, 2]


def test_ties_are_broken_by_the_smaller_product_id():
    events = make_events([("cart", 9), ("cart", 4), ("cart", 7)])

    assert popular_items(events, ["cart"], k=3) == [4, 7, 9]


def test_event_types_that_are_not_asked_for_are_ignored():
    events = make_events([("view", 5), ("view", 5), ("cart", 6)])

    assert popular_items(events, ["cart"], k=2) == [6]
