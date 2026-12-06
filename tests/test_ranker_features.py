import polars as pl
from pytest import approx

from realtime_recsys.item_cf import candidates
from realtime_recsys.ranker_features import (
    FEATURES,
    features_for_visitor,
    keep_cases_with_answer,
    ranker_rows,
)

# Input products A=1, B=2, C=3 (C is the last). Candidates Y=10, X=11, Z=12.
# Values are exact in binary (0.5, 0.25, 0.125), so the sums are exact.
NEIGHBORS = {
    1: [(11, 0.5), (10, 0.25)],  # A: X, Y
    2: [(11, 0.25)],  # B: X
    3: [(10, 0.5), (12, 0.125)],  # C: Y, Z
}


def test_features_match_hand_computed_values():
    result = features_for_visitor([1, 2, 3], NEIGHBORS)

    # Y = 0.25 + 0.5 and X = 0.5 + 0.25 tie at 0.75; the smaller id (Y) comes first.
    assert result == {
        "candidate": [10, 11, 12],
        "cf_rank": [1, 2, 3],
        "cf_score": [0.75, 0.75, 0.125],
        "cf_max": [0.5, 0.5, 0.125],
        "cf_last": [0.5, 0.0, 0.125],  # X is not a neighbor of C
        "cf_count": [2, 2, 1],
    }


def test_order_is_the_order_of_candidates():
    neighbors = {1: [(5, 0.3), (6, 0.9), (7, 0.1)], 2: [(7, 0.95), (1, 0.4)]}

    result = features_for_visitor([1, 2], neighbors, k=2)

    assert result["candidate"] == candidates([1, 2], neighbors, k=2)
    assert result["cf_rank"] == [1, 2]


def test_unknown_input_gives_no_candidates():
    result = features_for_visitor([99], NEIGHBORS)

    assert all(values == [] for values in result.values())


def test_rows_of_all_cases_with_labels():
    cases = pl.DataFrame({"input_items": [[1, 2, 3], [2]], "answer": [11, 50]})

    rows = ranker_rows(cases, NEIGHBORS)

    assert rows.columns == ["case", "candidate", *FEATURES, "label"]
    assert rows["case"].to_list() == [0, 0, 0, 1]
    assert rows["candidate"].to_list() == [10, 11, 12, 11]
    assert rows["label"].to_list() == [0, 1, 0, 0]
    assert rows["cf_score"].to_list() == approx([0.75, 0.75, 0.125, 0.25])


def test_only_cases_with_the_answer_are_kept_for_training():
    cases = pl.DataFrame({"input_items": [[1, 2, 3], [2]], "answer": [11, 50]})

    rows = keep_cases_with_answer(ranker_rows(cases, NEIGHBORS))

    # case 1 (answer 50) has no correct candidate, so it is dropped
    assert rows["case"].to_list() == [0, 0, 0]


def test_no_cases_give_an_empty_table():
    cases = pl.DataFrame(
        {"input_items": [[99]], "answer": [1]},
    )

    rows = ranker_rows(cases, NEIGHBORS)

    assert rows.height == 0
    assert rows.columns == ["case", "candidate", *FEATURES, "label"]
