"""Train the LightGBM ranker and order candidates by its score (decisions 0026, 0028)."""

import lightgbm as lgb
import polars as pl

SEED = 42


def group_sizes(rows):
    """The number of rows of each case, in the order of the rows (lambdarank needs it).

    The rows of a case must be next to each other, as ranker_rows gives them.
    """
    return rows.group_by("case", maintain_order=True).len()["len"].to_list()


def split_cases(rows, share=0.1, seed=SEED):
    """Hold out a random share of the cases (decision 0028). Returns (kept rows, held-out rows)."""
    cases = rows["case"].unique().sort()
    held = cases.sample(fraction=share, seed=seed)
    is_held = pl.col("case").is_in(held.implode())
    return rows.filter(~is_held), rows.filter(is_held)


def train_ranker(train_rows, watch_rows, objective, features, max_trees=1000, patience=50):
    """Train LightGBM with `objective` ("lambdarank" or "binary") on the columns `features`.

    Stops when NDCG@10 on watch_rows has not improved for `patience` trees.
    Both objectives get the groups, so NDCG@10 can be watched the same way.
    """
    params = {
        "objective": objective,
        "metric": "ndcg",
        "eval_at": [10],
        "seed": SEED,
        "deterministic": True,
        "verbose": -1,
    }
    train_set = lgb.Dataset(
        train_rows.select(features).to_numpy(),
        label=train_rows["label"].to_numpy(),
        group=group_sizes(train_rows),
        feature_name=list(features),
    )
    watch_set = lgb.Dataset(
        watch_rows.select(features).to_numpy(),
        label=watch_rows["label"].to_numpy(),
        group=group_sizes(watch_rows),
        reference=train_set,
    )
    return lgb.train(
        params,
        train_set,
        num_boost_round=max_trees,
        valid_sets=[watch_set],
        callbacks=[lgb.early_stopping(patience, verbose=False)],
    )


def answer_positions(rows, scores):
    """The position of the answer (label 1) in each case when candidates are ordered by score.

    Same order as top_k_per_case (higher score first, ties by the smaller candidate id).
    Returns a dict: case -> position (1 = first). Cases without the answer are missing.
    """
    ordered = (
        rows.select("case", "candidate", "label")
        .with_columns(score=pl.Series(scores))
        .sort(["case", "score", "candidate"], descending=[False, True, False])
        .with_columns(position=pl.int_range(1, pl.len() + 1).over("case"))
        .filter(pl.col("label") == 1)
    )
    return dict(zip(ordered["case"].to_list(), ordered["position"].to_list()))


def top_k_per_case(rows, scores, k=10):
    """The k candidates with the highest score in each case.

    scores: one number per row (higher is better). Ties are broken by the smaller candidate id.
    Returns a dict: case -> list of candidate ids. Cases without rows are missing.
    """
    top = (
        rows.select("case", "candidate")
        .with_columns(score=pl.Series(scores))
        .sort(["case", "score", "candidate"], descending=[False, True, False])
        .group_by("case", maintain_order=True)
        .head(k)
        .group_by("case", maintain_order=True)
        .agg("candidate")
    )
    return dict(zip(top["case"].to_list(), top["candidate"].to_list()))
