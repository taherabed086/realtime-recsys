"""Small helpers for the phase 7 error analysis (decision 0034)."""

import polars as pl


def failure_breakdown(positions, k=10):
    """Split cases by what happened to the answer.

    positions: a polars expression or column name with the answer position among the candidates
    (1 = first, null when the answer is not a candidate).
    Returns an expression with one of: "hit" (position <= k), "ranking miss" (a candidate below k),
    "retrieval miss" (not a candidate).
    """
    position = pl.col(positions) if isinstance(positions, str) else positions
    return (
        pl.when(position.is_null())
        .then(pl.lit("retrieval miss"))
        .when(position <= k)
        .then(pl.lit("hit"))
        .otherwise(pl.lit("ranking miss"))
    )


def length_group(input_items):
    """Expression: "1", "2", "3" or "4+" distinct input products."""
    n = pl.col(input_items).list.n_unique()
    return pl.when(n < 4).then(n.cast(pl.String)).otherwise(pl.lit("4+"))
