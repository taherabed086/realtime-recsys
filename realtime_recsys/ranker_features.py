"""Ranker rows: one row per item-CF candidate, with its features (decisions 0025, 0027, 0030).

features_for_visitor is the core: training (ranker_rows) and serving both call it,
so a feature is always computed the same way.
The neighbor table and the product table are inputs: the caller chooses their days (decision 0024).
"""

from array import array
import math

import numpy as np
import polars as pl

from realtime_recsys.item_cf import N_CANDIDATES, candidates

CF_FEATURES = ["cf_rank", "cf_score", "cf_max", "cf_last", "cf_count"]
PRODUCT_FEATURES = ["views_per_day", "carts_per_day", "purchases_per_day", "cart_rate", "price"]

# Version 1: item-CF signals only (decision 0027). Version 2: + product features (decision 0030).
FEATURES_V1 = CF_FEATURES
FEATURES_V2 = CF_FEATURES + PRODUCT_FEATURES
ALL_FEATURES = FEATURES_V2

_UNKNOWN_PRODUCT = (math.nan,) * len(PRODUCT_FEATURES)


def product_stats(events):
    """Product features from the table events (decision 0030).

    events needs the columns event_time, event_type, product_id, price.
    Counts are divided by the number of days in events, so a 10-day and a 17-day table give
    comparable values. cart_rate = (carts + purchases) / views, NaN when there are no views.
    price is the median price.
    Returns a dict: product id -> tuple of values in the order of PRODUCT_FEATURES.
    """
    n_days = events["event_time"].dt.date().n_unique()
    event = pl.col("event_type")
    stats = (
        events.group_by("product_id")
        .agg(
            views=(event == "view").sum(),
            carts=(event == "cart").sum(),
            purchases=(event == "purchase").sum(),
            price=pl.col("price").median(),
        )
        .with_columns(
            views_per_day=pl.col("views") / n_days,
            carts_per_day=pl.col("carts") / n_days,
            purchases_per_day=pl.col("purchases") / n_days,
            cart_rate=pl.when(pl.col("views") > 0)
            .then((pl.col("carts") + pl.col("purchases")) / pl.col("views"))
            .otherwise(math.nan),
        )
    )
    rows = stats.select("product_id", *PRODUCT_FEATURES).iter_rows()
    return {row[0]: row[1:] for row in rows}


def features_for_visitor(input_items, neighbors, products, k=N_CANDIDATES):
    """The candidates of one visitor and their features.

    cf_rank: position in the item-CF list (1 = first).
    cf_score: sum of the similarity to all input products (the item-CF score).
    cf_max: highest similarity to one input product.
    cf_last: similarity to the last (most recent) input product, 0 if not its neighbor.
    cf_count: number of input products that have the candidate as a neighbor.
    Product features come from `products` (product_stats); NaN for an unknown product.
    Returns a dict: "candidate" and every name in ALL_FEATURES -> a list, one value per candidate.
    """
    ranked = candidates(input_items, neighbors, k=k)
    wanted = set(ranked)

    total, best, count = {}, {}, {}
    for item in set(input_items):
        for other, score in neighbors.get(item, []):
            if other in wanted:
                total[other] = total.get(other, 0.0) + score
                best[other] = max(best.get(other, 0.0), score)
                count[other] = count.get(other, 0) + 1

    last = dict(neighbors.get(input_items[-1], [])) if input_items else {}

    result = {
        "candidate": ranked,
        "cf_rank": list(range(1, len(ranked) + 1)),
        "cf_score": [total[c] for c in ranked],
        "cf_max": [best[c] for c in ranked],
        "cf_last": [last.get(c, 0.0) for c in ranked],
        "cf_count": [count[c] for c in ranked],
    }
    stats = [products.get(c, _UNKNOWN_PRODUCT) for c in ranked]
    for position, name in enumerate(PRODUCT_FEATURES):
        result[name] = [values[position] for values in stats]
    return result


def ranker_rows(cases, neighbors, products, k=N_CANDIDATES):
    """The rows of all cases, for training and evaluation.

    cases needs the columns input_items and answer.
    case: the row number of the case in `cases`. The rows of a case are next to each other,
    in item-CF order, so the group sizes for lambdarank follow the order of `case`.
    label: 1 if the candidate is the answer, else 0.
    Nothing is dropped: cases without the answer among the candidates are kept (see keep_cases_with_answer).
    """
    # Compact arrays: 4 or 8 bytes per value instead of a Python object (about 25 million rows).
    columns = {"case": array("i"), "candidate": array("q")}
    for name in ALL_FEATURES:
        columns[name] = array("i") if name in ("cf_rank", "cf_count") else array("f")
    columns["label"] = array("b")

    for case, (input_items, answer) in enumerate(
        cases.select("input_items", "answer").iter_rows()
    ):
        values = features_for_visitor(input_items, neighbors, products, k=k)
        n = len(values["candidate"])
        columns["case"].extend([case] * n)
        columns["label"].extend([int(c == answer) for c in values["candidate"]])
        for name, value in values.items():
            columns[name].extend(value)

    return pl.DataFrame(
        {name: np.frombuffer(values, dtype=values.typecode) for name, values in columns.items()}
    )


def keep_cases_with_answer(rows):
    """Training only (decision 0025): drop the cases whose answer is not among the candidates."""
    return rows.filter(pl.col("label").sum().over("case") > 0)
