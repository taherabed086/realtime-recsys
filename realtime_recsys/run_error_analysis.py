"""Phase 7 error analysis on validation (decision 0034), from the saved predictions.

1. Failure breakdown: hit, ranking miss (a candidate below rank 10), retrieval miss (not a candidate).
2. Results by input length (distinct products).
4. New versus returning visitors (user seen in the train days).
Numbers are recorded in MLflow, experiment "error_analysis".

Needs data/processed/val_predictions.parquet (made by run_ranker.py).
Run: uv run python -m realtime_recsys.run_error_analysis
"""

import polars as pl

from realtime_recsys.analysis import failure_breakdown, length_group
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.split import split_by_day
from realtime_recsys.tracking import log_run

PREDICTIONS_PATH = PROCESSED_DATA_DIR / "val_predictions.parquet"
EXPERIMENT = "error_analysis"
MODELS = {"item-CF": "cf_answer_position", "ranker": "ranker_answer_position"}


def breakdown(predictions):
    """Analysis 1: share of hits, ranking misses and retrieval misses for each model."""
    print("=== 1. failure breakdown (share of all validation cases) ===")
    metrics = {}
    for model, column in MODELS.items():
        shares = (
            predictions.select(kind=failure_breakdown(column))["kind"]
            .value_counts(normalize=True)
            .sort("kind")
        )
        values = dict(zip(shares["kind"], shares["proportion"]))
        print(f"{model:8s} " + ", ".join(f"{kind} {share:.4f}" for kind, share in values.items()))
        for kind, share in values.items():
            metrics[f"{model}_{kind}".replace(" ", "_").replace("-", "")] = share

    # Among cases whose answer is a candidate, how often does each model put it in the top 10?
    reached = predictions.filter(pl.col("cf_answer_position").is_not_null())
    for model, column in MODELS.items():
        share = (reached[column] <= 10).mean()
        print(f"{model:8s} top 10 among cases whose answer is a candidate: {share:.4f}")
        metrics[f"{model}_top10_given_candidate".replace("-", "")] = share

    # Cases the ranker fixed or broke, compared with item-CF (no position = not a hit).
    cf_hit = (pl.col("cf_answer_position") <= 10).fill_null(False)
    ranker_hit = (pl.col("ranker_answer_position") <= 10).fill_null(False)
    changes = predictions.select(
        fixed=(ranker_hit & ~cf_hit).mean(), broken=(cf_hit & ~ranker_hit).mean()
    ).row(0, named=True)
    print(f"ranker fixed {changes['fixed']:.4f} of the cases and broke {changes['broken']:.4f}")
    metrics.update({"ranker_fixed": changes["fixed"], "ranker_broke": changes["broken"]})
    return metrics


def by_length(predictions):
    """Analysis 2: Recall@10 of both models and the retrieval reach, by input length."""
    print("\n=== 2. by input length (distinct products) ===")
    table = (
        predictions.with_columns(length=length_group("input_items"))
        .group_by("length")
        .agg(
            cases=pl.len(),
            cf_recall=(pl.col("cf_answer_position") <= 10).fill_null(False).mean(),
            ranker_recall=(pl.col("ranker_answer_position") <= 10).fill_null(False).mean(),
            reached=pl.col("cf_answer_position").is_not_null().mean(),
        )
        .with_columns(share=pl.col("cases") / pl.col("cases").sum())
        .sort("length")
    )
    print(
        f"{'length':>6} {'share':>6} {'item-CF@10':>10} {'ranker@10':>10} {'gain':>7} {'in 300':>7}"
    )
    metrics = {}
    for row in table.iter_rows(named=True):
        gain = row["ranker_recall"] - row["cf_recall"]
        print(
            f"{row['length']:>6} {row['share']:>6.3f} {row['cf_recall']:>10.4f} "
            f"{row['ranker_recall']:>10.4f} {gain:>+7.4f} {row['reached']:>7.4f}"
        )
        name = row["length"].replace("+", "plus")
        metrics[f"len{name}_cf_recall"] = row["cf_recall"]
        metrics[f"len{name}_ranker_recall"] = row["ranker_recall"]
    return metrics


def new_vs_returning(predictions):
    """Analysis 4: a visitor is returning if their user_id has any event in the train days (1-17)."""
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "user_session", "user_id"],
    )
    train, val, _ = split_by_day(events)
    train_users = train["user_id"].unique().implode()
    session_user = val.group_by("user_session").agg(pl.col("user_id").first())

    hit = {model: (pl.col(column) <= 10).fill_null(False) for model, column in MODELS.items()}
    table = (
        predictions.join(session_user, on="user_session", how="left")
        .with_columns(
            visitor=pl.when(pl.col("user_id").is_in(train_users))
            .then(pl.lit("returning"))
            .otherwise(pl.lit("new"))
        )
        .group_by("visitor")
        .agg(
            cases=pl.len(),
            cf_recall=hit["item-CF"].mean(),
            ranker_recall=hit["ranker"].mean(),
            reached=pl.col("cf_answer_position").is_not_null().mean(),
        )
        .with_columns(share=pl.col("cases") / pl.col("cases").sum())
        .sort("visitor")
    )

    print("\n=== 4. new versus returning visitors (user seen in train days 1-17) ===")
    print(
        f"{'visitor':>9} {'share':>6} {'item-CF@10':>10} {'ranker@10':>10} {'gain':>7} {'in 300':>7}"
    )
    metrics = {}
    for row in table.iter_rows(named=True):
        gain = row["ranker_recall"] - row["cf_recall"]
        print(
            f"{row['visitor']:>9} {row['share']:>6.3f} {row['cf_recall']:>10.4f} "
            f"{row['ranker_recall']:>10.4f} {gain:>+7.4f} {row['reached']:>7.4f}"
        )
        metrics[f"{row['visitor']}_share"] = row["share"]
        metrics[f"{row['visitor']}_cf_recall"] = row["cf_recall"]
        metrics[f"{row['visitor']}_ranker_recall"] = row["ranker_recall"]
    return metrics


def main():
    predictions = pl.read_parquet(PREDICTIONS_PATH)
    print(f"validation cases: {predictions.height:,}\n")
    metrics = breakdown(predictions) | by_length(predictions) | new_vs_returning(predictions)
    log_run(
        EXPERIMENT, "breakdown and input length", {"predictions": PREDICTIONS_PATH.name}, metrics
    )


if __name__ == "__main__":
    main()
