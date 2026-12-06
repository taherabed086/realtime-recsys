"""Ranker rows: one row per item-CF candidate, with its features (decisions 0025, 0027).

features_for_visitor is the core: training (ranker_rows) and serving both call it,
so a feature is always computed the same way.
The neighbor table is an input: the caller chooses its days (decision 0024).
"""

from array import array

import numpy as np
import polars as pl

from realtime_recsys.item_cf import N_CANDIDATES, candidates

# Version 1: item-CF signals only (decision 0027).
FEATURES = ["cf_rank", "cf_score", "cf_max", "cf_last", "cf_count"]


def features_for_visitor(input_items, neighbors, k=N_CANDIDATES):
    """The candidates of one visitor and their features.

    cf_rank: position in the item-CF list (1 = first).
    cf_score: sum of the similarity to all input products (the item-CF score).
    cf_max: highest similarity to one input product.
    cf_last: similarity to the last (most recent) input product, 0 if not its neighbor.
    cf_count: number of input products that have the candidate as a neighbor.
    Returns a dict: "candidate" and every name in FEATURES -> a list, one value per candidate.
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

    return {
        "candidate": ranked,
        "cf_rank": list(range(1, len(ranked) + 1)),
        "cf_score": [total[c] for c in ranked],
        "cf_max": [best[c] for c in ranked],
        "cf_last": [last.get(c, 0.0) for c in ranked],
        "cf_count": [count[c] for c in ranked],
    }


def ranker_rows(cases, neighbors, k=N_CANDIDATES):
    """The rows of all cases, for training and evaluation.

    cases needs the columns input_items and answer.
    case: the row number of the case in `cases`. The rows of a case are next to each other,
    in item-CF order, so the group sizes for lambdarank follow the order of `case`.
    label: 1 if the candidate is the answer, else 0.
    Nothing is dropped: cases without the answer among the candidates are kept (see keep_cases_with_answer).
    """
    # Compact arrays: 4 or 8 bytes per value instead of a Python object (about 25 million rows).
    columns = {
        "case": array("i"),
        "candidate": array("q"),
        "cf_rank": array("i"),
        "cf_score": array("f"),
        "cf_max": array("f"),
        "cf_last": array("f"),
        "cf_count": array("i"),
        "label": array("b"),
    }

    for case, (input_items, answer) in enumerate(
        cases.select("input_items", "answer").iter_rows()
    ):
        values = features_for_visitor(input_items, neighbors, k=k)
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
