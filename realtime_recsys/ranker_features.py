"""Ranker rows: one row per item-CF candidate, with its features (decisions 0025, 0027, 0030-0032).

features_for_visitor is the core: training (ranker_rows) and serving both call it,
so a feature is always computed the same way.
The neighbor table and the product table are inputs: the caller chooses their days (decision 0024).
"""

from array import array
from collections import Counter
import math
import statistics

import numpy as np
import polars as pl

from realtime_recsys.item_cf import N_CANDIDATES, candidates

CF_FEATURES = ["cf_rank", "cf_score", "cf_max", "cf_last", "cf_count"]
PRODUCT_FEATURES = ["views_per_day", "carts_per_day", "purchases_per_day", "cart_rate", "price"]
MATCH_FEATURES = [
    "same_category_last",
    "category_share",
    "same_brand_last",
    "brand_share",
    "price_ratio",
]
SESSION_FEATURES = ["n_input_products", "n_input_events"]
TRANSITION_FEATURES = ["trans_last", "trans_max"]

# Version 1: item-CF signals only (decision 0027). Version 2: + product features (decision 0030).
# Version 3: + match between the visitor and the candidate (decision 0031).
# Version 4: + session length (decision 0032). Version 5: v3 + sequential transitions.
FEATURES_V1 = CF_FEATURES
FEATURES_V2 = CF_FEATURES + PRODUCT_FEATURES
FEATURES_V3 = FEATURES_V2 + MATCH_FEATURES
FEATURES_V4 = FEATURES_V3 + SESSION_FEATURES
FEATURES_V5 = FEATURES_V3 + TRANSITION_FEATURES
ALL_FEATURES = FEATURES_V4 + TRANSITION_FEATURES
# The features of the final ranker: v4 added nothing (decision 0032); v5 did (decision 0037).
FINAL_FEATURES = FEATURES_V5

# A product table value: the PRODUCT_FEATURES values, then category id and brand (not model features).
_PRICE = PRODUCT_FEATURES.index("price")
_CATEGORY = len(PRODUCT_FEATURES)
_BRAND = _CATEGORY + 1
_UNKNOWN_PRODUCT = (math.nan,) * len(PRODUCT_FEATURES) + (None, None)


def product_stats(events):
    """product_frame as a dict: product id -> tuple of the PRODUCT_FEATURES values, category id, brand."""
    return product_dict(product_frame(events))


def product_dict(frame):
    """A product_frame (built now or loaded from a file) as the dict the features read."""
    rows = frame.select("product_id", *PRODUCT_FEATURES, "category_id", "brand").iter_rows()
    return {row[0]: row[1:] for row in rows}


def product_frame(events):
    """Product features from the table events (decision 0030).

    events needs the columns event_time, event_type, product_id, price, category_id, brand.
    Counts are divided by the number of days in events, so a 10-day and a 17-day table give
    comparable values. cart_rate = (carts + purchases) / views, NaN when there are no views.
    price is the median price. brand is the most frequent non-empty brand, None if never known.
    Returns the columns product_id, the PRODUCT_FEATURES, category_id and brand.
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
            category_id=pl.col("category_id").first(),
            brand=pl.col("brand").drop_nulls().mode().sort().first(),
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
    return stats.select("product_id", *PRODUCT_FEATURES, "category_id", "brand")


def features_for_visitor(input_items, neighbors, products, k=N_CANDIDATES, transitions=None):
    """The candidates of one visitor and their features.

    cf_rank: position in the item-CF list (1 = first).
    cf_score: sum of the similarity to all input products (the item-CF score).
    cf_max: highest similarity to one input product.
    cf_last: similarity to the last (most recent) input product, 0 if not its neighbor.
    cf_count: number of input products that have the candidate as a neighbor.
    Product features come from `products` (product_stats); NaN for an unknown product.
    Match features (decision 0031) compare the candidate with the input products known in `products`:
    same_category_last / same_brand_last: 1 or 0 against the last input product, NaN if unknown;
    category_share / brand_share: share of the distinct known input products with the same value;
    price_ratio: candidate price / median price of the known input products.
    n_input_products / n_input_events: distinct input products / input events (same for every candidate).
    trans_last: P(candidate viewed right after the last input product), from `transitions`
    (transition_table); trans_max: the highest such probability from any input product; 0 if none.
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
    result.update(_match_features(input_items, stats, products))
    result["n_input_products"] = [len(set(input_items))] * len(ranked)
    result["n_input_events"] = [len(input_items)] * len(ranked)

    transitions = transitions or {}
    after_last = transitions.get(input_items[-1], {}) if input_items else {}
    after_any = [transitions[p] for p in set(input_items) if p in transitions]
    result["trans_last"] = [after_last.get(c, 0.0) for c in ranked]
    result["trans_max"] = [max((t.get(c, 0.0) for t in after_any), default=0.0) for c in ranked]
    return result


def _match_features(input_items, candidate_stats, products):
    """The MATCH_FEATURES of the candidates (decision 0031)."""
    known = [products[p] for p in set(input_items) if p in products]
    categories = Counter(values[_CATEGORY] for values in known)
    brands = Counter(values[_BRAND] for values in known if values[_BRAND] is not None)
    n_brands = sum(brands.values())
    prices = [values[_PRICE] for values in known if not math.isnan(values[_PRICE])]
    median_price = statistics.median(prices) if prices else math.nan
    if median_price == 0:  # clean prices are above 0; keep the division safe anyway
        median_price = math.nan

    last = products.get(input_items[-1], _UNKNOWN_PRODUCT) if input_items else _UNKNOWN_PRODUCT
    last_category, last_brand = last[_CATEGORY], last[_BRAND]

    def same(value, other):
        return math.nan if value is None or other is None else float(value == other)

    result = {name: [] for name in MATCH_FEATURES}
    for values in candidate_stats:
        category, brand = values[_CATEGORY], values[_BRAND]
        result["same_category_last"].append(same(category, last_category))
        result["category_share"].append(
            categories[category] / len(known) if known and category is not None else math.nan
        )
        result["same_brand_last"].append(same(brand, last_brand))
        result["brand_share"].append(
            brands[brand] / n_brands if n_brands and brand is not None else math.nan
        )
        result["price_ratio"].append(values[_PRICE] / median_price)
    return result


def ranker_rows(cases, neighbors, products, k=N_CANDIDATES, transitions=None):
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
        columns[name] = (
            array("i") if name in ("cf_rank", "cf_count", *SESSION_FEATURES) else array("f")
        )
    columns["label"] = array("b")

    for case, (input_items, answer) in enumerate(
        cases.select("input_items", "answer").iter_rows()
    ):
        values = features_for_visitor(
            input_items, neighbors, products, k=k, transitions=transitions
        )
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
