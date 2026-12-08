"""Build what serving loads and write it to models/ (decisions 0036, 0037, 0038).

- The ranker: FINAL_FEATURES, the validated recipe shifted by 7 days (training cases 18-24, tables 1-17),
  as in decision 0036.
- The tables: neighbors (500 per product), transitions and products from days 1-24, for the whole catalog.
At the end, the saved files are loaded back and checked against the dict version on test-day visitors:
the features must be identical.

Run: uv run python -m realtime_recsys.export_artifacts   (about 10 minutes)
"""

import math
import time

import numpy as np
import polars as pl

from realtime_recsys.artifacts import load_artifacts, save_artifacts
from realtime_recsys.baselines import popular_items
from realtime_recsys.cases import build_cases
from realtime_recsys.config import MODELS_DIR, PROCESSED_DATA_DIR
from realtime_recsys.item_cf import N_NEIGHBORS, item_similarity, to_neighbors
from realtime_recsys.ranker import split_cases, train_ranker
from realtime_recsys.ranker_features import (
    FINAL_FEATURES,
    features_for_visitor,
    keep_cases_with_answer,
    product_frame,
)
from realtime_recsys.run_ranker import SEED, rows_for
from realtime_recsys.split import split_by_day
from realtime_recsys.tracking import git_commit
from realtime_recsys.transitions import N_TRANSITIONS, transition_frame

N_CHECK = 1000  # test-day visitors used to check the saved tables
N_POPULAR = 1000  # popular products kept for the fallback (decision 0039)


def same(a, b):
    return all(
        (isinstance(x, float) and math.isnan(x) and math.isnan(y)) or x == y
        for x, y in zip(a, b, strict=True)
    )


def check(artifacts, neighbors, transitions, products, test):
    """The loaded tables must give the same candidates and features as the dicts built in memory."""
    cases = build_cases(test).sample(N_CHECK, seed=SEED)
    items = cases["input_items"].explode().unique()
    # Dicts only for the products these visitors touched (the whole dict would need several GB).
    wanted = neighbors.filter(pl.col("product_id").is_in(items.implode()))
    dict_neighbors = to_neighbors(wanted)
    dict_transitions = {}
    for product, other, score in transitions.filter(
        pl.col("product_id").is_in(items.implode())
    ).iter_rows():
        dict_transitions.setdefault(product, {})[other] = score

    for input_items in cases["input_items"].to_list():
        expected = features_for_visitor(
            input_items, dict_neighbors, products, transitions=dict_transitions
        )
        actual = features_for_visitor(
            input_items,
            artifacts["neighbors"],
            artifacts["products"],
            transitions=artifacts["transitions"],
        )
        for name, values in expected.items():
            assert same(values, actual[name]), f"{name} differs for {input_items}"
    print(f"check: {N_CHECK} test-day visitors give identical candidates and features")


def main():
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=[
            "event_time",
            "user_session",
            "event_type",
            "product_id",
            "price",
            "category_id",
            "brand",
        ],
    )
    train, val, test = split_by_day(events)
    before_test = pl.concat([train, val])

    # The ranker (decision 0036 recipe, FINAL_FEATURES of decision 0037).
    start = time.time()
    _, train_rows = rows_for(train, val)
    fit_rows, watch_rows = split_cases(keep_cases_with_answer(train_rows))
    del train_rows
    model = train_ranker(fit_rows, watch_rows, "lambdarank", FINAL_FEATURES)
    print(f"ranker: {model.best_iteration} trees, {time.time() - start:.0f}s")
    del fit_rows, watch_rows

    # The tables, from days 1-24, for every product.
    start = time.time()
    neighbors = item_similarity(before_test, top_n=N_NEIGHBORS, n_chunks=32)
    transitions = transition_frame(before_test)
    products = product_frame(before_test)
    # Fallback list (decision 0039): the popularity baseline of decision 0017, from days 1-24.
    popular = popular_items(before_test, ["view", "cart", "purchase"], k=N_POPULAR)
    print(
        f"tables: {neighbors.height:,} neighbor pairs, {transitions.height:,} transitions, "
        f"{products.height:,} products, {time.time() - start:.0f}s"
    )

    metadata = {
        "features": list(FINAL_FEATURES),
        "n_trees": model.best_iteration,
        "ranker_training": {"table_days": "1-17", "case_days": "18-24"},
        "table_days": "1-24",
        "n_neighbors": N_NEIGHBORS,
        "n_transitions": N_TRANSITIONS,
        "n_popular": N_POPULAR,
        "git_commit": git_commit(),
    }
    save_artifacts(MODELS_DIR, model, neighbors, transitions, products, popular, metadata)
    print(f"saved to {MODELS_DIR}")

    start = time.time()
    artifacts = load_artifacts(MODELS_DIR)
    print(f"loaded back in {time.time() - start:.1f}s")
    check(artifacts, neighbors, transitions, artifacts["products"], test)
    # The model file must score like the model in memory.
    sample = np.random.default_rng(SEED).random((100, len(FINAL_FEATURES)))
    assert np.allclose(model.predict(sample), artifacts["model"].predict(sample))
    print("check: the saved model gives the same scores")


if __name__ == "__main__":
    main()
