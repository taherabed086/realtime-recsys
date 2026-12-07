import polars as pl

from realtime_recsys.ranker import answer_positions, group_sizes, split_cases, top_k_per_case

ROWS = pl.DataFrame(
    {
        "case": [0, 0, 0, 2, 2, 5],
        "candidate": [10, 11, 12, 20, 21, 30],
    }
)


def test_group_sizes_follow_the_order_of_the_rows():
    assert group_sizes(ROWS) == [3, 2, 1]


def test_top_k_orders_each_case_by_score():
    scores = [0.1, 0.9, 0.5, 0.2, 0.2, 0.7]

    top = top_k_per_case(ROWS, scores, k=2)

    # case 2: a tie, so the smaller candidate id comes first
    assert top == {0: [11, 12], 2: [20, 21], 5: [30]}


def test_answer_positions_use_the_same_order_as_top_k():
    rows = ROWS.with_columns(label=pl.Series([0, 0, 1, 0, 1, 0]))
    scores = [0.1, 0.9, 0.5, 0.2, 0.2, 0.7]

    # case 0: 12 is second after 11; case 2: tie, 21 comes after 20; case 5 has no answer
    assert answer_positions(rows, scores) == {0: 2, 2: 2}


def test_split_keeps_every_case_whole_and_on_one_side():
    rows = pl.DataFrame({"case": [i // 3 for i in range(300)], "candidate": list(range(300))})

    kept, held = split_cases(rows, share=0.1)

    assert held["case"].n_unique() == 10
    assert set(kept["case"]) & set(held["case"]) == set()
    assert kept.height + held.height == rows.height
    assert held.group_by("case").len()["len"].to_list() == [3] * 10
