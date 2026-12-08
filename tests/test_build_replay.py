from datetime import datetime

import polars as pl

from realtime_recsys.build_replay import replay_sessions


def test_sessions_keep_time_order_types_and_the_limit():
    events = pl.DataFrame(
        {
            "user_session": ["a", "a", "a", "b", None],
            "event_time": [datetime(2019, 10, 25, 10, m) for m in [2, 0, 1, 0, 0]],
            "event_type": ["cart", "view", "view", "view", "view"],
            "product_id": [3, 1, 2, 9, 7],
        }
    )

    sessions = replay_sessions(events, n_sessions=10, max_events=2)

    # sorted by session id; "a" in time order and cut to 2 events; the row without a session is dropped
    assert sessions == [[[1, "view"], [2, "view"]], [[9, "view"]]]
