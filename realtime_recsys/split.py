import polars as pl

train_days = list(range(1, 18))
val_days = list(range(18, 25))
test_days = list(range(25, 32))


def split_by_day(events):
    day = pl.col("event_time").dt.day()
    events = events.with_columns(
        split=pl.when(day.is_in(train_days))
        .then(pl.lit("train"))
        .when(day.is_in(val_days))
        .then(pl.lit("val"))
        .when(day.is_in(test_days))
        .then(pl.lit("test"))
        .otherwise(pl.lit("other"))
    )

    train = events.filter(pl.col("split") == "train")
    val = events.filter(pl.col("split") == "val")
    test = events.filter(pl.col("split") == "test")

    if train.height + val.height + test.height != events.height:
        raise ValueError("Some rows are not in any split.")

    return train, val, test
