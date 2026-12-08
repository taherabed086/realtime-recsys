"""Speed of the Recommender in one process, before any API (phase 8).

Loads models/ (export_artifacts.py) and times recommend() on real visitors from the test days
(their input products, as in the evaluation cases). Reports p50 / p95 / p99 in milliseconds,
also split into the feature step and the model step.

Run: uv run python -m realtime_recsys.run_latency
"""

import time

import numpy as np
import polars as pl

from realtime_recsys.cases import build_cases
from realtime_recsys.config import MODELS_DIR, PROCESSED_DATA_DIR
from realtime_recsys.ranker_features import features_for_visitor
from realtime_recsys.recommender import Recommender
from realtime_recsys.split import split_by_day

N_VISITORS = 2000
SEED = 42


def percentiles(name, millis):
    p50, p95, p99 = np.percentile(millis, [50, 95, 99])
    print(
        f"{name:10s} p50 {p50:6.1f} ms   p95 {p95:6.1f} ms   p99 {p99:6.1f} ms   max {max(millis):6.1f} ms"
    )


def main():
    start = time.time()
    recommender = Recommender.from_directory(MODELS_DIR)
    print(f"loaded in {time.time() - start:.1f}s")

    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "user_session", "event_type", "product_id"],
    )
    _, _, test = split_by_day(events)
    visitors = build_cases(test).sample(N_VISITORS, seed=SEED)["input_items"].to_list()

    recommender.recommend(visitors[0])  # warm-up: the first call pays one-time costs
    total, feature_step, fallback = [], [], 0
    for items in visitors:
        t0 = time.perf_counter()
        result = recommender.recommend(items)
        total.append((time.perf_counter() - t0) * 1000)
        fallback += any(r["source"] == "popular" for r in result)

        t0 = time.perf_counter()
        features_for_visitor(
            items, recommender.neighbors, recommender.products, transitions=recommender.transitions
        )
        feature_step.append((time.perf_counter() - t0) * 1000)

    print(f"{N_VISITORS} test-day visitors; lists with popular fill: {fallback / N_VISITORS:.2%}")
    percentiles("total", total)
    percentiles("features", feature_step)
    percentiles("model etc.", [t - f for t, f in zip(total, feature_step)])


if __name__ == "__main__":
    main()
