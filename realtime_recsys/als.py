"""ALS model setup (decision 0019)."""

import polars as pl
from scipy.sparse import csr_matrix

# view < cart < purchase (decision 0019)
EVENT_WEIGHTS = {"view": 1, "cart": 3, "purchase": 5}


def build_interactions(events, weights=None):
    """The table of the model: one row per session, one column per product.

    events needs the columns user_session, event_type and product_id.
    The value of a cell is the sum of the weights of the events of that session on that product.
    Returns (matrix, product_ids): matrix[row, column] is a sparse table, and
    product_ids[column] is the product id of that column.
    """
    weights = weights or EVENT_WEIGHTS

    # Step 1: give each event its weight (view -> 1, cart -> 3, purchase -> 5).
    weighted = events.drop_nulls("user_session").select(
        "user_session",
        "product_id",
        weight=pl.col("event_type").replace_strict(weights, return_dtype=pl.Float32),
    )

    # Step 2: one number per (session, product): the sum of the weights.
    totals = weighted.group_by("user_session", "product_id").agg(pl.col("weight").sum())

    # Step 3: turn session texts and product ids into row and column numbers 0, 1, 2, ...
    product_ids = totals["product_id"].unique().sort()
    totals = totals.with_columns(
        row=pl.col("user_session").rank("dense").cast(pl.Int32) - 1,
        column=pl.col("product_id").rank("dense").cast(pl.Int32) - 1,
    )

    # Step 4: a sparse matrix keeps only the cells that are not empty.
    shape = (totals["row"].max() + 1, product_ids.len())
    matrix = csr_matrix(
        (totals["weight"].to_numpy(), (totals["row"].to_numpy(), totals["column"].to_numpy())),
        shape=shape,
    )
    return matrix, product_ids.to_numpy()
