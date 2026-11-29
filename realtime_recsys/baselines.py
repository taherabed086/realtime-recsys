import polars as pl


def popular_items(events, event_types, k=10):
    """The k products with the most events of the given types.

    events needs the columns event_type and product_id.
    event_types is a list such as ["cart", "purchase"] or ["view"].
    Returns a list of product ids, the most popular first.
    Ties are broken by the smaller product_id, so the result is always the same.
    """
    # Step 1: keep only the events we want to count (pandas: events[events.event_type.isin(...)])
    wanted = events.filter(pl.col("event_type").is_in(event_types))

    # Step 2: count the events of each product (pandas: value_counts)
    counts = wanted.group_by("product_id").agg(pl.len().alias("n"))

    # Step 3: most events first, then take the top k
    top = counts.sort(["n", "product_id"], descending=[True, False]).head(k)

    return top["product_id"].to_list()
