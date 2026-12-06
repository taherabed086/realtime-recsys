"""What are the 300 item-CF candidates made of? (phase 5, before the retriever goal decision)

For each validation case (20,000 random cases, seed 42) we compare two lists of 300 products:
- pure: only products that come from item similarity (may be shorter than 300);
- filled: the same list, filled up to 300 from the popular list (as item-CF works today).
This is done for two sizes of the neighbor table (top_n = 100 and 500).

Run: uv run python -m realtime_recsys.run_candidate_analysis
"""

import statistics

import polars as pl

from realtime_recsys.als import build_interactions, train_als, visitor_recommender
from realtime_recsys.baselines import popular_items
from realtime_recsys.cases import build_cases
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.item_cf import candidates, item_similarity, recommend, to_neighbors
from realtime_recsys.metrics import recall_at_k
from realtime_recsys.split import split_by_day

SAMPLE_SIZE = 20_000
SEED = 42
N_CANDIDATES = 300
TOP_N_VALUES = [100, 500]
BUDGET = 497


def main():
    # Step 1: read the clean events, split by day, build the validation cases and sample them.
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "user_session", "event_type", "product_id"],
    )
    train, val, _ = split_by_day(events)
    cases = build_cases(val).sample(SAMPLE_SIZE, seed=SEED)
    popular = popular_items(train, ["view", "cart", "purchase"], k=1000)
    sample_items = cases["input_items"].explode().unique()
    print(f"sampled validation cases: {cases.height}")

    for top_n in TOP_N_VALUES:
        # Step 2: neighbors only for the products that appear in the sampled inputs.
        similarity = item_similarity(train, items=sample_items, top_n=top_n, n_chunks=32)
        neighbors = to_neighbors(similarity)
        del similarity

        n_pure = []
        hits_pure, hits_filled, hits_filled_10 = [], [], []
        for input_items, answer in cases.select("input_items", "answer").iter_rows():
            pure = candidates(input_items, neighbors, k=N_CANDIDATES)
            filled = recommend(input_items, neighbors, popular, k=N_CANDIDATES)
            n_pure.append(len(pure))
            hits_pure.append(recall_at_k(pure, [answer], N_CANDIDATES))
            hits_filled.append(recall_at_k(filled, [answer], N_CANDIDATES))
            hits_filled_10.append(recall_at_k(filled, [answer], 10))

        # Step 3: print how the 300 are made and how often the answer is in them.
        n = len(n_pure)
        print(f"\n=== top_n = {top_n} ===")
        print(
            f"products from similarity per case: mean {statistics.mean(n_pure):.1f}, "
            f"median {statistics.median(n_pure):.0f}"
        )
        print(
            f"share of cases with fewer than {N_CANDIDATES} from similarity: "
            f"{sum(x < N_CANDIDATES for x in n_pure) / n:.4f}"
        )
        print(f"share of cases with 0 from similarity: {sum(x == 0 for x in n_pure) / n:.4f}")
        print(f"Recall@300 pure (similarity only): {sum(hits_pure) / n:.4f}")
        print(f"Recall@300 filled (as today):      {sum(hits_filled) / n:.4f}")
        print(f"Recall@10 filled:                  {sum(hits_filled_10) / n:.4f}")

    # Step 4: train ALS once on the train days with the fixed settings (decision 0020).
    matrix, product_ids = build_interactions(train)
    item_vectors = train_als(matrix)
    del matrix
    als_for = visitor_recommender(item_vectors, product_ids, [], k=BUDGET)

    # The loop ends with top_n = 500 (the largest table): the next analyses use it.
    budget_test(cases, neighbors, als_for)
    length_analysis(train, cases, neighbors, als_for)


def budget_test(cases, neighbors, als_for, budget=BUDGET, n_cf=N_CANDIDATES):
    """Same number of products: item-CF alone, or item-CF followed by ALS (no filler).

    A: the first `budget` products of pure item-CF.
    B: the first `n_cf` products of pure item-CF, then ALS products not already in them,
       until `budget` products.
    als_for must return at least `budget` products.
    """
    rows = {"cf_300": [], "als_300": [], "cf_budget": [], "cf_then_als": [], "only_als": []}
    size_cf, size_mix = [], []
    for input_items, answer in cases.select("input_items", "answer").iter_rows():
        cf = candidates(input_items, neighbors, k=budget)
        als = als_for(input_items)
        first = cf[:n_cf]
        in_first = set(first)
        extra = [p for p in als if p not in in_first][: budget - len(first)]
        mix = first + extra

        rows["cf_300"].append(answer in first)
        rows["als_300"].append(answer in als[:n_cf])
        rows["cf_budget"].append(answer in cf)
        rows["cf_then_als"].append(answer in mix)
        rows["only_als"].append(answer in extra)
        size_cf.append(len(cf))
        size_mix.append(len(mix))

    n = cases.height
    print(f"\n=== same budget: {budget} products, no filler ===")
    print(f"Recall@300 pure item-CF (top_n 500):        {sum(rows['cf_300']) / n:.4f}")
    print(f"Recall@300 pure ALS:                        {sum(rows['als_300']) / n:.4f}")
    print(f"A: Recall@{budget} pure item-CF:              {sum(rows['cf_budget']) / n:.4f}")
    print(f"B: Recall@{budget} item-CF 300 + ALS:         {sum(rows['cf_then_als']) / n:.4f}")
    print(f"   found only by the ALS part of B:         {sum(rows['only_als']) / n:.4f}")
    print(f"mean list size A: {statistics.mean(size_cf):.1f}, B: {statistics.mean(size_mix):.1f}")
    print(
        f"share of cases where A has fewer than {budget}: "
        f"{sum(s < budget for s in size_cf) / n:.4f}"
    )


def length_group(input_items):
    """1, 2, 3 or 4+: the number of distinct products in the input."""
    n = len(set(input_items))
    return str(n) if n < 4 else "4+"


def length_analysis(train, cases, neighbors, als_for):
    """Recall@10 and Recall@300 of pure item-CF and pure ALS, by input length.

    Also: the share of cases whose answer never appears in the train days.
    No retriever built from train can find such an answer.
    """
    train_items = set(train["product_id"].unique().to_list())

    groups = {}
    for input_items, answer in cases.select("input_items", "answer").iter_rows():
        cf = candidates(input_items, neighbors, k=N_CANDIDATES)
        als = als_for(input_items)[:N_CANDIDATES]
        row = groups.setdefault(length_group(input_items), [0, 0, 0, 0, 0, 0])
        row[0] += 1
        row[1] += answer in cf[:10]
        row[2] += answer in cf
        row[3] += answer in als[:10]
        row[4] += answer in als
        row[5] += answer not in train_items

    n = cases.height
    print("\n=== by input length (distinct products), pure lists ===")
    print(
        f"{'length':>6} {'cases':>6} {'share':>6} {'CF@10':>6} {'CF@300':>7} "
        f"{'ALS@10':>7} {'ALS@300':>8} {'ans not in train':>17}"
    )
    total = [0] * 6
    for name in ["1", "2", "3", "4+"]:
        row = groups.get(name, [0] * 6)
        total = [t + r for t, r in zip(total, row)]
        c = row[0]
        print(
            f"{name:>6} {c:>6} {c / n:>6.3f} {row[1] / c:>6.4f} {row[2] / c:>7.4f} "
            f"{row[3] / c:>7.4f} {row[4] / c:>8.4f} {row[5] / c:>17.4f}"
        )
    print(
        f"{'all':>6} {n:>6} {1:>6.3f} {total[1] / n:>6.4f} {total[2] / n:>7.4f} "
        f"{total[3] / n:>7.4f} {total[4] / n:>8.4f} {total[5] / n:>17.4f}"
    )
    known = n - total[5]
    print(
        f"cases whose answer is in train: {known} ({known / n:.4f}); "
        f"item-CF Recall@300 on them: {total[2] / known:.4f}"
    )


if __name__ == "__main__":
    main()
