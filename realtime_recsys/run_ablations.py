"""Phase 7, step c (decision 0034): ablations of the final ranker on validation.

Each run removes ONE feature group from the final features (version 3) and retrains on the same rows,
so the drop in Recall@10 is what that group adds on top of the others (not what it added when it came in).
The full model is retrained too, as the reference and as a reproducibility check (0.5002 / 0.3056).
Numbers are recorded in MLflow, experiment "ablations".

Run: uv run python -m realtime_recsys.run_ablations   (about 20 minutes)
"""

import time

import polars as pl

from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.ranker import split_cases, top_k_per_case, train_ranker
from realtime_recsys.ranker_features import (
    CF_FEATURES,
    FINAL_FEATURES,
    MATCH_FEATURES,
    PRODUCT_FEATURES,
    keep_cases_with_answer,
)
from realtime_recsys.run_ranker import DAYS, SEED, evaluate_top, rows_for
from realtime_recsys.split import split_by_day
from realtime_recsys.tracking import log_run

EXPERIMENT = "ablations"
GROUPS = {"cf": CF_FEATURES, "product": PRODUCT_FEATURES, "match": MATCH_FEATURES}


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
    train, val, _ = split_by_day(events)
    day = pl.col("event_time").dt.day()

    # Same rows as run_ranker.py (decisions 0024, 0025, 0028).
    _, train_rows = rows_for(train.filter(day <= 10), train.filter(day >= 11))
    fit_rows, watch_rows = split_cases(keep_cases_with_answer(train_rows))
    val_cases, val_rows = rows_for(train, val)
    print(f"validation cases: {val_cases.height:,}\n")

    runs = {"full (v3)": FINAL_FEATURES}
    for group, removed in GROUPS.items():
        runs[f"without {group}"] = [f for f in FINAL_FEATURES if f not in removed]

    results = {}
    for name, features in runs.items():
        start = time.time()
        model = train_ranker(fit_rows, watch_rows, "lambdarank", features)
        scores = model.predict(val_rows.select(features).to_numpy())
        recall, ndcg = evaluate_top(val_cases, top_k_per_case(val_rows, scores))
        results[name] = (recall, ndcg)
        print(
            f"{name}: {len(features)} features, {model.best_iteration} trees, {time.time() - start:.0f}s"
        )
        log_run(
            EXPERIMENT,
            name,
            {"features": ",".join(features), "objective": "lambdarank", "seed": SEED, **DAYS},
            {
                "recall_at_10": recall,
                "ndcg_at_10": ndcg,
                "recall_drop": results["full (v3)"][0] - recall,
                "n_trees": model.best_iteration,
            },
        )

    full_recall, full_ndcg = results["full (v3)"]
    print(f"\n{'model':16s} {'Recall@10':>9} {'NDCG@10':>9} {'drop R@10':>10} {'drop NDCG':>10}")
    for name, (recall, ndcg) in results.items():
        print(
            f"{name:16s} {recall:9.4f} {ndcg:9.4f} "
            f"{full_recall - recall:10.4f} {full_ndcg - ndcg:10.4f}"
        )


if __name__ == "__main__":
    main()
