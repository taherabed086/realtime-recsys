"""Train the ranker (version 1 features) and compare it with item-CF order on validation.

Decisions 0024 to 0028:
- training rows: neighbor table from days 1-10, cases from days 11-17, cases without the answer dropped;
  10% of them held out for early stopping;
- validation rows: neighbor table from days 1-17, all cases from days 18-24, nothing dropped.

Run: uv run python -m realtime_recsys.run_ranker
"""

import time

import polars as pl

from realtime_recsys.cases import build_cases
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.item_cf import item_similarity, to_neighbors
from realtime_recsys.metrics import ndcg_at_k, recall_at_k
from realtime_recsys.ranker import split_cases, top_k_per_case, train_ranker
from realtime_recsys.ranker_features import FEATURES, keep_cases_with_answer, ranker_rows
from realtime_recsys.split import split_by_day


def rows_for(table_events, case_events):
    """Cases from case_events, with candidates and features from a table built on table_events."""
    cases = build_cases(case_events)
    items = cases["input_items"].explode().unique()
    neighbors = to_neighbors(item_similarity(table_events, items=items, n_chunks=32))
    return cases, ranker_rows(cases, neighbors)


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
        columns=["event_time", "user_session", "event_type", "product_id"],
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

    # Step 5: train with both objectives (decision 0026) and order by the model score.
    for objective in ["lambdarank", "binary"]:
        start = time.time()
        model = train_ranker(fit_rows, watch_rows, objective)
        scores = model.predict(val_rows.select(FEATURES).to_numpy())
        results[f"ranker, {objective}"] = evaluate_top(val_cases, top_k_per_case(val_rows, scores))
        gains = model.feature_importance("gain")
        importance = {name: int(round(gain)) for name, gain in zip(FEATURES, gains)}
        print(
            f"{objective}: {model.best_iteration} trees, {time.time() - start:.0f}s; "
            f"importance (gain): {importance}"
        )

    print(f"\n{'model':22s} {'Recall@10':>9s} {'NDCG@10':>9s}")
    for name, (recall, ndcg) in results.items():
        print(f"{name:22s} {recall:9.4f} {ndcg:9.4f}")


if __name__ == "__main__":
    main()
