"""Sequential transitions between products (ranker features trans_last and trans_max).

item-CF says two products appear in the same session; a transition says B was viewed right after A.
"""

import polars as pl

N_TRANSITIONS = 500  # next products kept for each product, like the neighbor table


def transition_table(events, items=None, top_n=N_TRANSITIONS):
    """transition_frame as a dict: product A -> dict(product B -> probability)."""
    result = {}
    frame = transition_frame(events, items, top_n)
    for product, other, p in frame.iter_rows():
        result.setdefault(product, {})[other] = p
    return result


def transition_frame(events, items=None, top_n=N_TRANSITIONS):
    """P(next product = B | product A), from the given (table) events.

    events needs the columns user_session, event_time, product_id.
    In each session, events are ordered by time and repeats of the same product in a row are merged
    (A, A, B becomes A, B); each pair of neighbors A -> B is one transition.
    P(B | A) = transitions A -> B / all transitions that start at A.
    items: if given, only transitions that start at these products are kept (saves memory).
    Returns the columns product_id (A), other_id (B), score (the probability), at most top_n rows per A,
    the same columns as item_similarity.
    """
    session = "user_session"
    steps = (
        events.select(session, "event_time", "product_id")
        .sort([session, "event_time"], maintain_order=True)
        .filter(pl.col("product_id") != pl.col("product_id").shift(1).over(session).fill_null(-1))
        .with_columns(next_id=pl.col("product_id").shift(-1).over(session))
        .drop_nulls("next_id")
    )
    if items is not None:
        steps = steps.filter(pl.col("product_id").is_in(items.implode()))

    return (
        steps.group_by("product_id", "next_id")
        .agg(n=pl.len())
        .with_columns(p=pl.col("n") / pl.col("n").sum().over("product_id"))
        .sort(["product_id", "p", "next_id"], descending=[False, True, False])
        .group_by("product_id", maintain_order=True)
        .head(top_n)
        .select("product_id", other_id="next_id", score="p")
    )
