"""Phase 7, step d (decisions 0034 and 0036): the final evaluation on the test days, run ONCE.

The validated recipe is shifted by 7 days and retrained:
- training rows: neighbor table from days 1-17, cases from days 18-24 (cases without the answer dropped,
  10% held out for early stopping);
- test rows: neighbor table from days 1-24, all cases from days 25-31.
On the same test cases: popularity and item-CF baselines, item-CF order on the ranker candidates,
the final ranker; then the same for purchase-only answers. Logged to MLflow, experiment "test".

Run: uv run python -m realtime_recsys.run_test   (about 20 minutes)
"""

import polars as pl

from realtime_recsys.baselines import popular_items
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.evaluate import evaluate
from realtime_recsys.item_cf import item_similarity, recommend, to_neighbors
from realtime_recsys.ranker import split_cases, top_k_per_case, train_ranker
from realtime_recsys.ranker_features import FINAL_FEATURES, keep_cases_with_answer
from realtime_recsys.run_ranker import SEED, evaluate_top, rows_for
from realtime_recsys.split import split_by_day
from realtime_recsys.tracking import log_run

EXPERIMENT = "test"
DAYS = {
    "train_table_days": "1-17",
    "train_case_days": "18-24",
    "test_table_days": "1-24",
    "test_case_days": "25-31",
}


def baselines(before_test, cases):
    """Popularity and item-CF exactly as in decisions 0017 and 0018, learned from days 1-24."""
    popular = popular_items(before_test, ["view", "cart", "purchase"], k=1000)
    items = cases["input_items"].explode().unique()
    neighbors = to_neighbors(item_similarity(before_test, items=items, top_n=100, n_chunks=32))
    models = {
        "popularity": lambda input_items: recommend(input_items, {}, popular),
        "item-CF": lambda input_items: recommend(input_items, neighbors, popular),
    }
    return {name: evaluate(cases, model) for name, model in models.items()}


def report(results, answer_types):
    """Print and log a dict name -> (Recall@10, NDCG@10)."""
    print(f"\nanswers: {answer_types}")
    print(f"{'model':16s} {'Recall@10':>9s} {'NDCG@10':>9s}")
    for name, (recall, ndcg) in results.items():
        print(f"{name:16s} {recall:9.4f} {ndcg:9.4f}")
        log_run(
            EXPERIMENT,
            f"{name}, {answer_types}",
            {"model": name, "answer_types": answer_types, "seed": SEED, **DAYS},
            {"recall_at_10": recall, "ndcg_at_10": ndcg},
        )


def main():
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=[
            "event_time",
            "user_session",
            "event_type",
            "product_id",
            "price",
            "category_id",
            "brand",
        ],
    )
    train, val, test = split_by_day(events)
    before_test = pl.concat([train, val])

    # Training rows: the validated recipe shifted by 7 days (decision 0036).
    _, train_rows = rows_for(train, val)
    fit_rows, watch_rows = split_cases(keep_cases_with_answer(train_rows))
    del train_rows
    model = train_ranker(fit_rows, watch_rows, "lambdarank", FINAL_FEATURES)
    print(
        f"training cases: {fit_rows['case'].n_unique():,}; held out: "
        f"{watch_rows['case'].n_unique():,}; trees: {model.best_iteration}"
    )
    del fit_rows, watch_rows

    for answer_types in [("cart", "purchase"), ("purchase",)]:
        cases, rows = rows_for(before_test, test, answer_types)
        print(f"\ntest cases ({'/'.join(answer_types)}): {cases.height:,} ({rows.height:,} rows)")
        results = {
            name: (r["recall"], r["ndcg"]) for name, r in baselines(before_test, cases).items()
        }
        results["item-CF order"] = evaluate_top(cases, top_k_per_case(rows, -rows["cf_rank"]))
        scores = model.predict(rows.select(FINAL_FEATURES).to_numpy())
        results["ranker"] = evaluate_top(cases, top_k_per_case(rows, scores))
        report(results, "/".join(answer_types))


if __name__ == "__main__":
    main()
