import math

import lightgbm as lgb
import numpy as np
import polars as pl
import pytest

from realtime_recsys.artifacts import (
    NeighborTable,
    TransitionTable,
    load_artifacts,
    save_artifacts,
)
from realtime_recsys.item_cf import to_neighbors
from realtime_recsys.ranker_features import PRODUCT_FEATURES, features_for_visitor

# Rows not grouped by product on purpose; inside a product, best first.
PAIRS = pl.DataFrame(
    {
        "product_id": [3, 1, 1, 2, 3],
        "other_id": [10, 11, 10, 11, 12],
        "score": [0.5, 0.5, 0.25, 0.25, 0.125],
    }
)


def test_neighbor_table_answers_like_the_dict():
    table, expected = NeighborTable(PAIRS), to_neighbors(PAIRS)

    for product in [1, 2, 3]:
        assert table.get(product, []) == expected[product]
    assert table.get(99, []) == []
    assert 1 in table and 99 not in table
    assert len(table) == 3


def test_transition_table_answers_like_the_dict():
    table = TransitionTable(PAIRS)

    assert table[1] == {11: 0.5, 10: 0.25}
    assert table.get(3, {}) == {10: 0.5, 12: 0.125}
    assert table.get(99, {}) == {}
    with pytest.raises(KeyError):
        table[99]


def test_features_are_identical_with_compact_tables():
    products = {
        1: (9.0, 1.0, 0.5, 0.17, 300.0, 100, "samsung"),
        10: (4.0, 0.5, 0.25, 0.1875, 270.0, 100, "xiaomi"),
    }
    transitions = {1: {11: 0.5, 10: 0.25}, 3: {10: 0.5, 12: 0.125}}

    expected = features_for_visitor([1, 2, 3], to_neighbors(PAIRS), products, transitions=transitions)
    actual = features_for_visitor(
        [1, 2, 3], NeighborTable(PAIRS), products, transitions=TransitionTable(PAIRS)
    )

    assert expected.keys() == actual.keys()
    for name in expected:
        assert all(
            (isinstance(a, float) and math.isnan(a) and math.isnan(b)) or a == b
            for a, b in zip(expected[name], actual[name], strict=True)
        ), name


def test_save_and_load_round_trip(tmp_path):
    rng = np.random.default_rng(0)
    x, y = rng.random((50, 2)), rng.integers(0, 2, 50)
    model = lgb.train({"objective": "binary", "verbose": -1}, lgb.Dataset(x, y), 3)
    products = pl.DataFrame(
        {
            "product_id": [1, 2],
            **{name: [1.0, math.nan] for name in PRODUCT_FEATURES},
            "category_id": [100, 200],
            "brand": ["apple", None],
        }
    )

    save_artifacts(tmp_path, model, PAIRS, PAIRS, products, [7, 5, 9], {"features": ["a", "b"]})
    loaded = load_artifacts(tmp_path)

    assert loaded["popular"] == [7, 5, 9]
    assert np.allclose(loaded["model"].predict(x), model.predict(x))
    assert loaded["neighbors"].get(1) == [(11, 0.5), (10, 0.25)]
    assert loaded["transitions"][3] == {10: 0.5, 12: 0.125}
    assert loaded["products"][1] == (1.0,) * len(PRODUCT_FEATURES) + (100, "apple")
    assert loaded["products"][2][-1] is None
    assert loaded["metadata"] == {"features": ["a", "b"]}
