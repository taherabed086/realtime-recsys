"""Train the ranker (the last two feature versions) and compare it with item-CF order on validation.

Decisions 0024 to 0032:
- training rows: neighbor table from days 1-10, cases from days 11-17, cases without the answer dropped;
  10% of them held out for early stopping;
- validation rows: neighbor table from days 1-17, all cases from days 18-24, nothing dropped.
Every result is also recorded in MLflow, experiment "ranker" (decision 0033).
The validation predictions of the final model are saved for the analyses (decision 0034).

Run: uv run python -m realtime_recsys.run_ranker
"""

import time

import polars as pl

from realtime_recsys.cases import build_cases
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.item_cf import item_similarity, to_neighbors
from realtime_recsys.metrics import ndcg_at_k, recall_at_k
from realtime_recsys.ranker import answer_positions, split_cases, top_k_per_case, train_ranker
from realtime_recsys.ranker_features import (
    FEATURES_V3,
    FEATURES_V5,
    FINAL_FEATURES,
    keep_cases_with_answer,
    product_stats,
    ranker_rows,
)
from realtime_recsys.split import split_by_day
from realtime_recsys.tracking import log_run
from realtime_recsys.transitions import transition_table

EXPERIMENT = "ranker"
PREDICTIONS_PATH = PROCESSED_DATA_DIR / "val_predictions.parquet"
SEED = 42
DAYS = {
    "train_table_days": "1-10",
    "train_case_days": "11-17",
    "val_table_days": "1-17",
    "val_case_days": "18-24",
}


def rows_for(table_events, case_events, answer_types=("cart", "purchase")):
    """Cases from case_events, with candidates and features from tables built on table_events."""
    cases = build_cases(case_events, answer_types)
    items = cases["input_items"].explode().unique()
    neighbors = to_neighbors(item_similarity(table_events, items=items, n_chunks=32))
    transitions = transition_table(table_events, items=items)
    rows = ranker_rows(cases, neighbors, product_stats(table_events), transitions=transitions)
    return cases, rows


def evaluate_top(cases, top, k=10):
    """Mean Recall@k and NDCG@k over ALL cases; a case without candidates counts as a miss."""
    recalls, ndcgs = [], []
    for case, answer in enumerate(cases["answer"]):
        recommended = top.get(case, [])
        recalls.append(recall_at_k(recommended, [answer], k))
        ndcgs.append(ndcg_at_k(recommended, [answer], k))
    return sum(recalls) / len(recalls), sum(ndcgs) / len(ndcgs)


def main():
    # Step 1: read the clean events and split them by day.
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
    train, val, _ = split_by_day(events)
    day = pl.col("event_time").dt.day()

    # Step 2: training rows (decision 0024) and the held-out cases (decision 0028).
    _, train_rows = rows_for(train.filter(day <= 10), train.filter(day >= 11))
    train_rows = keep_cases_with_answer(train_rows)
    fit_rows, watch_rows = split_cases(train_rows)
    print(
        f"training cases: {fit_rows['case'].n_unique():,} ({fit_rows.height:,} rows); "
        f"held out: {watch_rows['case'].n_unique():,}"
    )

    # Step 3: validation rows: table from all train days, every validation case.
    val_cases, val_rows = rows_for(train, val)
    print(f"validation cases: {val_cases.height:,} ({val_rows.height:,} rows)")

    # Step 4: item-CF order on the same rows is the fair comparison (same candidates).
    results = {
        "item-CF order": evaluate_top(val_cases, top_k_per_case(val_rows, -val_rows["cf_rank"]))
    }
    recall, ndcg = results["item-CF order"]
    log_run(
        EXPERIMENT,
        "item-CF order",
        {"model": "item-CF order", **DAYS},
        {"recall_at_10": recall, "ndcg_at_10": ndcg},
    )

    # Step 5: train on the same rows; only the features or the objective change.
    # Each version adds one group of features (decision 0027); the objective is lambdarank (0029).
    # Only the final version and the one being tried are trained; older results are in CLAUDE.md.
    runs = [
        ("v3", FEATURES_V3, "lambdarank"),
        ("v5", FEATURES_V5, "lambdarank"),
    ]
    for version, features, objective in runs:
        start = time.time()
        model = train_ranker(fit_rows, watch_rows, objective, features)
        scores = model.predict(val_rows.select(features).to_numpy())
        name = f"ranker {version}, {objective}"
        results[name] = evaluate_top(val_cases, top_k_per_case(val_rows, scores))
        gains = model.feature_importance("gain")
        total = sum(gains)
        importance = ", ".join(
            f"{feature} {gain / total:.0%}" for feature, gain in zip(features, gains)
        )
        seconds = time.time() - start
        print(f"{name}: {model.best_iteration} trees, {seconds:.0f}s")
        print(f"   share of gain: {importance}")

        recall, ndcg = results[name]
        log_run(
            EXPERIMENT,
            name,
            {
                "model": "lightgbm",
                "features": version,
                "objective": objective,
                "seed": SEED,
                **DAYS,
            },
            {
                "recall_at_10": recall,
                "ndcg_at_10": ndcg,
                "n_trees": model.best_iteration,
                "train_seconds": seconds,
                **{f"gain_share_{f}": g / total for f, g in zip(features, gains)},
            },
        )
        if features == FINAL_FEATURES:
            final_scores, final_model = scores, model

    print(f"\n{'model':26s} {'Recall@10':>9s} {'NDCG@10':>9s}")
    for name, (recall, ndcg) in results.items():
        print(f"{name:26s} {recall:9.4f} {ndcg:9.4f}")

    # Step 6: save the validation predictions for the phase 7 analyses (decision 0034).
    save_predictions(val_cases, val_rows, final_scores)

    # Step 7: purchase-only answers, reported next to cart or purchase (decision 0011).
    evaluate_purchase_only(train, val, final_model)


def evaluate_purchase_only(train, val, model):
    """item-CF order and the final ranker on validation cases whose answer is the first purchase."""
    cases, rows = rows_for(train, val, answer_types=("purchase",))
    print(f"\npurchase-only validation cases: {cases.height:,} ({rows.height:,} rows)")
    scores = model.predict(rows.select(FINAL_FEATURES).to_numpy())
    for name, model_scores in [("item-CF order", -rows["cf_rank"]), ("ranker final", scores)]:
        recall, ndcg = evaluate_top(cases, top_k_per_case(rows, model_scores))
        print(f"{name + ', purchase only':26s} {recall:9.4f} {ndcg:9.4f}")
        log_run(
            EXPERIMENT,
            f"{name}, purchase only",
            {"model": name, "answer_types": "purchase", **DAYS},
            {"recall_at_10": recall, "ndcg_at_10": ndcg},
        )


def save_predictions(cases, rows, ranker_scores):
    """One row per validation case: its top 10 and the answer position, item-CF and ranker."""
    cf_scores = -rows["cf_rank"]
    cf_top, ranker_top = top_k_per_case(rows, cf_scores), top_k_per_case(rows, ranker_scores)
    # The top 50 lets business rules (rules.py) be measured without retraining.
    ranker_top50 = top_k_per_case(rows, ranker_scores, k=50)
    cf_pos, ranker_pos = answer_positions(rows, cf_scores), answer_positions(rows, ranker_scores)
    n = range(cases.height)
    predictions = cases.select("user_session", "input_items", "answer").with_columns(
        cf_top10=pl.Series([cf_top.get(c, []) for c in n], dtype=pl.List(pl.Int64)),
        ranker_top10=pl.Series([ranker_top.get(c, []) for c in n], dtype=pl.List(pl.Int64)),
        ranker_top50=pl.Series([ranker_top50.get(c, []) for c in n], dtype=pl.List(pl.Int64)),
        cf_answer_position=pl.Series([cf_pos.get(c) for c in n], dtype=pl.Int32),
        ranker_answer_position=pl.Series([ranker_pos.get(c) for c in n], dtype=pl.Int32),
    )
    predictions.write_parquet(PREDICTIONS_PATH)
    print(f"saved {predictions.height:,} validation predictions to {PREDICTIONS_PATH}")


if __name__ == "__main__":
    main()
