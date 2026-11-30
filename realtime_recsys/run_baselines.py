"""Reproduce the baseline results on the validation days (decision 0018).

Run: uv run python -m realtime_recsys.run_baselines
"""

import polars as pl

from realtime_recsys.baselines import popular_items
from realtime_recsys.cases import build_cases
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.evaluate import evaluate
from realtime_recsys.item_cf import item_similarity, recommend, to_neighbors
from realtime_recsys.split import split_by_day


def main():
    # Step 1: read the clean events and split them by day.
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "user_session", "event_type", "product_id"],
    )
    train, val, _ = split_by_day(events)

    # Step 2: the questions come from validation, the models learn from train only.
    cases = build_cases(val)
    popular = popular_items(train, ["view", "cart", "purchase"], k=1000)
    similarity = item_similarity(
        train, items=cases["input_items"].explode().unique(), top_n=100, n_chunks=32
    )
    neighbors = to_neighbors(similarity)

    # Step 3: each model is a function from the input items to 10 products.
    def popularity(input_items):
        return recommend(input_items, {}, popular)

    def item_cf(input_items):
        return recommend(input_items, neighbors, popular)

    def item_cf_last_item(input_items):
        # Scores come from the last product only, but no input product may be recommended.
        longer = recommend(input_items[-1:], neighbors, popular, k=10 + len(input_items))
        seen = set(input_items)
        return [product for product in longer if product not in seen][:10]

    models = {
        "popularity": popularity,
        "item-CF": item_cf,
        "item-CF, last item only": item_cf_last_item,
    }

    # Step 4: evaluate every model on the same cases.
    print(f"validation cases: {cases.height}")
    print(f"{'model':26s} {'Recall@10':>9s} {'NDCG@10':>9s}")
    for name, model in models.items():
        result = evaluate(cases, model, k=10)
        print(f"{name:26s} {result['recall']:9.4f} {result['ndcg']:9.4f}")


if __name__ == "__main__":
    main()
