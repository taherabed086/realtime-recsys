import polars as pl


def build_cases(events):
    """One test case per session: the products seen before the answer, and the answer.

    events needs the columns user_session, event_type, product_id, and its rows
    must be in time order (as they are after split_by_day).
    Returns the columns user_session, input_items, answer.
    """
    # Step 1: number the events inside each session: 0, 1, 2, ... (pandas: groupby(...).cumcount())
    events = events.with_columns(pos=pl.int_range(pl.len()).over("user_session"))

    # Step 2: find the answer of each session: its first cart or purchase.
    only_answers = events.filter(pl.col("event_type").is_in(["cart", "purchase"]))
    answers = only_answers.group_by("user_session").agg(
        pl.col("pos").min().alias("answer_pos"),
        pl.col("product_id").first().alias("answer"),
    )

    # Step 3: find the first event on the answer product, of any type.
    with_answer = events.join(answers, on="user_session")
    on_answer_product = with_answer.filter(pl.col("product_id") == pl.col("answer"))
    first_touch = on_answer_product.group_by("user_session").agg(
        pl.col("pos").min().alias("first_touch")
    )

    # Step 4: the input is every product seen before the first touch.
    # A session whose first touch is at position 0 has no rows left, so it disappears here.
    with_touch = with_answer.join(first_touch, on="user_session")
    before_touch = with_touch.filter(pl.col("pos") < pl.col("first_touch"))
    cases = before_touch.group_by("user_session").agg(
        pl.col("product_id").alias("input_items"),
        pl.col("answer").first(),
    )

    return cases
