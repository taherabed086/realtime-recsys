from datetime import datetime

import polars as pl
from pytest import approx

from realtime_recsys.transitions import transition_table


def events(rows):
    """rows: (session, minute, product)."""
    return pl.DataFrame(
        {
            "user_session": [r[0] for r in rows],
            "event_time": [datetime(2019, 10, 1, 10, r[1]) for r in rows],
            "product_id": [r[2] for r in rows],
        }
    )


def test_transitions_match_hand_computed_values():
    table = transition_table(
        events(
            [
                # session s1: 1, 1, 2, 3 -> repeats merged: 1->2, 2->3
                ("s1", 0, 1),
                ("s1", 1, 1),
                ("s1", 2, 2),
                ("s1", 3, 3),
                # session s2 (rows out of time order on purpose): 1, 3 -> 1->3
                ("s2", 5, 3),
                ("s2", 4, 1),
                # session s3: 1, 2 -> 1->2
                ("s3", 0, 1),
                ("s3", 1, 2),
            ]
        )
    )

    # From 1: twice to 2, once to 3. From 2: once to 3. Nothing starts at 3.
    assert table[1] == {2: approx(2 / 3), 3: approx(1 / 3)}
    assert table[2] == {3: 1.0}
    assert 3 not in table


def test_no_transition_across_sessions():
    table = transition_table(events([("s1", 0, 1), ("s2", 1, 2)]))

    assert table == {}


def test_items_and_top_n_limit_the_table():
    rows = [("s1", 0, 1), ("s1", 1, 2), ("s2", 0, 1), ("s2", 1, 2), ("s3", 0, 1), ("s3", 1, 3)]
    rows += [("s4", 0, 5), ("s4", 1, 6)]

    table = transition_table(events(rows), items=pl.Series([1]), top_n=1)

    # only transitions from 1 are kept, and only its most likely next product
    assert table == {1: {2: approx(2 / 3)}}
