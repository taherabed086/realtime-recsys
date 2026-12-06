"""What are the 300 item-CF candidates made of? (phase 5, before the retriever goal decision)

For each validation case (20,000 random cases, seed 42) we compare two lists of 300 products:
- pure: only products that come from item similarity (may be shorter than 300);
- filled: the same list, filled up to 300 from the popular list (as item-CF works today).
This is done for two sizes of the neighbor table (top_n = 100 and 500).

Run: uv run python -m realtime_recsys.run_candidate_analysis
"""

import statistics

import polars as pl

from realtime_recsys.baselines import popular_items
from realtime_recsys.cases import build_cases
from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.item_cf import item_similarity, recommend, to_neighbors
from realtime_recsys.metrics import recall_at_k
from realtime_recsys.split import split_by_day

SAMPLE_SIZE = 20_000
SEED = 42
N_CANDIDATES = 300
TOP_N_VALUES = [100, 500]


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
            pure = recommend(input_items, neighbors, [], k=N_CANDIDATES)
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
        del neighbors


if __name__ == "__main__":
    main()
