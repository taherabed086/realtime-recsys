"""Item-based collaborative filtering on sessions (decision 0018)."""

import polars as pl

# The retriever settings of decision 0022.
N_NEIGHBORS = 500  # neighbors kept for each product
N_CANDIDATES = 300  # candidates given to the ranker


def item_similarity(events, items=None, top_n=N_NEIGHBORS, n_chunks=1):
    """The most similar products of each product.

    similarity(a, b) = sessions with both / sqrt(sessions with a * sessions with b)

    events needs the columns user_session and product_id.
    items: if given, neighbors are computed only for these product ids (saves time).
    top_n: how many neighbors to keep for each product.
    n_chunks: compute in this many parts to use less memory; the result is the same.
    Returns the columns product_id, other_id, score.
    """
    # Step 1: each product counts once per session. A hash is smaller than the session text.
    pairs_base = (
        events.drop_nulls("user_session")
        .select(session=pl.col("user_session").hash(), product_id=pl.col("product_id"))
        .unique()
    )

    # Step 2: in how many sessions does each product appear?
    sizes = pairs_base.group_by("product_id").agg(n=pl.len())
    others = pairs_base.rename({"product_id": "other_id"})

    left = pairs_base
    if items is not None:
        left = left.filter(pl.col("product_id").is_in(pl.Series(items).implode()))

    parts = []
    for chunk in range(n_chunks):
        part = left.filter(pl.col("product_id") % n_chunks == chunk)

        # Step 3: meet every product with the others of its session, and count the sessions.
        together = (
            part.join(others, on="session")
            .filter(pl.col("product_id") != pl.col("other_id"))
            .group_by("product_id", "other_id")
            .agg(together=pl.len())
        )

        # Step 4: divide by the popularity of both products.
        scored = (
            together.join(sizes, on="product_id")
            .join(sizes.rename({"product_id": "other_id", "n": "n_other"}), on="other_id")
            .with_columns(score=pl.col("together") / (pl.col("n") * pl.col("n_other")).sqrt())
        )

        # Step 5: keep the top_n most similar products of each product.
        parts.append(
            scored.sort(["product_id", "score", "other_id"], descending=[False, True, False])
            .group_by("product_id", maintain_order=True)
            .head(top_n)
            .select("product_id", "other_id", "score")
        )

    return pl.concat(parts)


def to_neighbors(similarity):
    """Turn the similarity table into a dict: product id -> list of (other id, score)."""
    neighbors = {}
    for product_id, other_id, score in similarity.iter_rows():
        neighbors.setdefault(product_id, []).append((other_id, score))
    return neighbors


def recommend(input_items, neighbors, popular, k=10):
    """k products for one visitor.

    The scores of all input products are added. Products already in the input are never
    recommended. Empty places are filled from the popular list.
    With neighbors = {} the result is the popularity baseline.
    """
    seen = set(input_items)
    scores = {}
    for item in seen:
        for other, score in neighbors.get(item, []):
            if other not in seen:
                scores[other] = scores.get(other, 0) + score

    # Highest score first; ties are broken by the smaller product id.
    result = sorted(scores, key=lambda product: (-scores[product], product))[:k]

    for product in popular:
        if len(result) == k:
            break
        if product not in seen and product not in result:
            result.append(product)

    return result


def candidates(input_items, neighbors, k=N_CANDIDATES):
    """The retriever (decision 0022): up to k products from item similarity only.

    Never filled from the popular list, so the list may be shorter than k.
    Training, evaluation and serving must all get their candidates from this function.
    """
    return recommend(input_items, neighbors, popular=[], k=k)
