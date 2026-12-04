"""ALS model setup (decision 0019)."""

from implicit.als import AlternatingLeastSquares
import numpy as np
import polars as pl
from scipy.sparse import csr_matrix

# view < cart < purchase (decision 0019)
EVENT_WEIGHTS = {"view": 1, "cart": 3, "purchase": 5}


def build_interactions(events, weights=None, max_weight=9):
    """The table of the model: one row per session, one column per product.

    events needs the columns user_session, event_type and product_id.
    The value of a cell is the sum of the weights of the events of that session on that product,
    but never more than max_weight (decision 0020: huge cells hurt; None keeps them).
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
    if max_weight is not None:
        matrix.data = np.minimum(matrix.data, max_weight)
    return matrix, product_ids.to_numpy()


def train_als(matrix, factors=128, iterations=15, seed=42, regularization=0.1):
    """Train ALS on the session x product matrix.

    Returns the vectors of the products: one row per column of the matrix.
    """
    model = AlternatingLeastSquares(
        factors=factors,
        iterations=iterations,
        regularization=regularization,
        random_state=seed,
        use_gpu=False,
    )
    model.fit(matrix)
    return np.asarray(model.item_factors)


def visitor_recommender(item_vectors, product_ids, popular, k=10, cosine=False):
    """A function: input product ids -> k product ids, using the mean of their vectors.

    cosine=True: vectors are scaled to length 1, so the closeness is the angle between them.
    cosine=False: the vectors are used as they are (dot product), so long vectors score higher.
    Input products are never recommended. Products unknown to the model are ignored.
    If no input product is known, or places are left, they are filled from the popular list.
    """
    lengths = np.linalg.norm(item_vectors, axis=1, keepdims=True)
    unit = item_vectors / np.maximum(lengths, 1e-12) if cosine else item_vectors
    column_of = {int(product): column for column, product in enumerate(product_ids)}

    def recommend_for(input_items):
        columns = sorted({column_of[p] for p in input_items if p in column_of})
        result = []
        if columns:
            visitor = unit[columns].mean(axis=0)
            scores = unit @ visitor
            scores[columns] = -np.inf  # never recommend what the visitor already saw
            best = np.argpartition(-scores, min(k, len(scores) - 1))[:k]
            best = best[np.argsort(-scores[best])]
            result = [int(product_ids[c]) for c in best if np.isfinite(scores[c])]

        seen = set(input_items)
        for product in popular:
            if len(result) >= k:
                break
            if product not in seen and product not in result:
                result.append(product)
        return result[:k]

    return recommend_for
