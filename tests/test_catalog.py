import polars as pl

from realtime_recsys.catalog import build_catalog


def test_catalog_takes_the_most_frequent_value_and_the_median_price():
    events = pl.DataFrame(
        {
            "product_id": [1, 1, 1, 2, 2, 3],
            "category_code": ["phone", "phone", None, "tv", "audio", None],
            "brand": ["acme", None, "acme", "beta", "alpha", None],
            "price": [10.0, 12.0, 30.0, 5.0, 7.0, 3.0],
        }
    )

    catalog = build_catalog(events)

    assert catalog.to_dicts() == [
        # nulls do not count; the median of 10, 12, 30 is 12; every event counts in n_events
        {"product_id": 1, "category_code": "phone", "brand": "acme", "price": 12.0, "n_events": 3},
        # a tie is broken by the smallest value, so the result never changes between runs
        {"product_id": 2, "category_code": "audio", "brand": "alpha", "price": 6.0, "n_events": 2},
        # never known: null, the store shows its own placeholder
        {"product_id": 3, "category_code": None, "brand": None, "price": 3.0, "n_events": 1},
    ]
