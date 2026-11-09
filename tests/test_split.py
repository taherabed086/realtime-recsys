from datetime import datetime

import polars as pl

from realtime_recsys.split import split_by_day


def events_on_days(days):
    return pl.DataFrame(
        {
            "event_time": [datetime(2019, 10, d, 12, 0, 0) for d in days],
            "user_id": list(range(len(days))),
        }
    )


def test_split_puts_boundary_days_in_the_right_part():
    df = events_on_days([1, 17, 18, 24, 25, 31])

    train, val, test = split_by_day(df)

    assert train["event_time"].dt.day().to_list() == [1, 17]
    assert val["event_time"].dt.day().to_list() == [18, 24]
    assert test["event_time"].dt.day().to_list() == [25, 31]


def test_split_loses_no_row():
    df = events_on_days(list(range(1, 32)))

    train, val, test = split_by_day(df)

    assert train.height == 17
    assert val.height == 7
    assert test.height == 7
    assert train.height + val.height + test.height == df.height


def test_split_keeps_the_original_row_order():
    df = events_on_days([5, 3, 1, 20, 18, 30, 26])

    train, val, test = split_by_day(df)

    assert train["event_time"].dt.day().to_list() == [5, 3, 1]
    assert val["event_time"].dt.day().to_list() == [20, 18]
    assert test["event_time"].dt.day().to_list() == [30, 26]
