"""Phase 7, step b (decision 0034): measure the soft category-diversity rule on validation.

Compares the ranker top 10 before and after `diversify` (2 of 10 places for other categories):
Recall@10, NDCG@10, categories per top 10, and the share of lists the rule changed.
Numbers are recorded in MLflow, experiment "rules".

Needs data/processed/val_predictions.parquet with ranker_top50 (made by run_ranker.py).
Run: uv run python -m realtime_recsys.run_rules
"""

import polars as pl

from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.metrics import ndcg_at_k, recall_at_k
from realtime_recsys.rules import diversify
from realtime_recsys.split import split_by_day
from realtime_recsys.tracking import log_run

PREDICTIONS_PATH = PROCESSED_DATA_DIR / "val_predictions.parquet"
EXPERIMENT = "rules"
OTHER_SLOTS = 2


def category_map():
    """Product id -> category id, from the train days (what serving would know)."""
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "product_id", "category_id"],
    )
    train, _, _ = split_by_day(events)
    table = train.group_by("product_id").agg(pl.col("category_id").first())
    return dict(zip(table["product_id"], table["category_id"]))


def summarize(lists, answers, category_of):
    """Mean Recall@10, NDCG@10 and categories per list."""
    n = len(lists)
    recall = sum(recall_at_k(top, [a]) for top, a in zip(lists, answers)) / n
    ndcg = sum(ndcg_at_k(top, [a]) for top, a in zip(lists, answers)) / n
    categories = sum(len({category_of.get(p) for p in top}) for top in lists) / n
    return recall, ndcg, categories


def main():
    predictions = pl.read_parquet(PREDICTIONS_PATH)
    category_of = category_map()
    answers = predictions["answer"].to_list()
    top50 = predictions["ranker_top50"].to_list()

    before = [top[:10] for top in top50]
    # Safety check: the first 10 of the top 50 must be the saved top 10.
    assert before == predictions["ranker_top10"].to_list()
    after = [diversify(top, category_of, k=10, other_slots=OTHER_SLOTS) for top in top50]

    changed = sum(b != a for b, a in zip(before, after)) / len(before)
    print(f"validation cases: {len(before):,}; lists changed by the rule: {changed:.4f}\n")
    print(f"{'':16s} {'Recall@10':>9} {'NDCG@10':>9} {'categories/top10':>17}")
    metrics = {"lists_changed": changed}
    for name, lists in [("ranker", before), ("ranker + rule", after)]:
        recall, ndcg, categories = summarize(lists, answers, category_of)
        print(f"{name:16s} {recall:9.4f} {ndcg:9.4f} {categories:17.2f}")
        key = name.replace(" + ", "_").replace(" ", "_")
        metrics |= {
            f"{key}_recall10": recall,
            f"{key}_ndcg10": ndcg,
            f"{key}_categories": categories,
        }
    log_run(
        EXPERIMENT, f"diversify, other_slots={OTHER_SLOTS}", {"other_slots": OTHER_SLOTS}, metrics
    )


if __name__ == "__main__":
    main()
