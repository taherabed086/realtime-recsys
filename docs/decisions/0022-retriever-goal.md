# 0022: The goal of the retriever, and item-CF as the retriever

- Status: accepted
- Date: 2026-12-06
- Replaces the goal set in 0020 ("Recall@10 above 0.4242") for retrieval models.

## Problem
The system has two stages. The retriever quickly brings a large set of candidates;
the ranker (phase 6) then orders this set and keeps the top 10.
Decision 0020 judged retrieval models by Recall@10, the metric of the final list.
But the ranker can only rank what the retriever gives it: an answer at position 150 can still
be moved to the top, an answer at position 400 is lost. So Recall@10 was the wrong goal for the retriever.

We also had to check two things from 0020: the union test (item-CF + ALS, about 497 products)
was never compared with item-CF alone at the same size, and item-CF lists were filled
from the popular list, so part of its Recall@300 did not come from item-CF.

## Measurements
Validation days, 20,000 random cases (seed 42), code in `realtime_recsys/run_candidate_analysis.py`.
"Pure" means no products from the popular list.

| Retriever | Recall@300 | Recall@497 |
|---|---|---|
| item-CF, 100 neighbors per product, filled from popular | 0.8399 | |
| item-CF, 100 neighbors, pure | 0.7898 | |
| item-CF, 500 neighbors, pure | 0.8385 | 0.8590 |
| ALS (settings of 0020), pure | 0.6071 | |
| item-CF top 300 + ALS top 197 (no duplicates), pure | | 0.8567 |

- With 100 neighbors, 88% of the cases got fewer than 300 products from item-CF (mean 157);
  the popular list added 0.05 to Recall@300. With 500 neighbors only 3% got fewer than 300.
- By input length (distinct products), pure lists, 500 neighbors:

| Length | Share of cases | item-CF @10 | item-CF @300 | ALS @10 | ALS @300 |
|---|---|---|---|---|---|
| 1 | 47.0% | 0.4502 | 0.8234 | 0.3321 | 0.6452 |
| 2 | 19.8% | 0.4467 | 0.8598 | 0.3012 | 0.6211 |
| 3 | 10.7% | 0.4280 | 0.8597 | 0.2445 | 0.5744 |
| 4+ | 22.6% | 0.3296 | 0.8413 | 0.1990 | 0.5310 |

- Only 0.49% of the answers never appear in the train days. On the other cases item-CF
  Recall@300 is 0.8426: most misses are products the model has seen, not new products.

## Options considered
Metric for the retriever:
1. Recall@10: the metric of the final list / punishes the retriever for the ranker's job.
2. Recall@300: did the answer reach the ranker / says nothing about the order inside the 300.

Retriever:
1. item-CF alone: strongest measured, simple, no training / cannot find products never seen with others in train.
2. item-CF + ALS: second source / at the same budget it is worse than item-CF alone (0.8567 vs 0.8590).
3. item-CF + two-tower: unknown, not built yet.

## Decision
- A retriever is measured by Recall@300 on pure lists (no popular filler).
- The list size is 300 as a starting point.
- item-CF is the retriever, with 500 neighbors per product instead of 100.
- ALS is not used as a retriever. Its score may be tried as a ranker feature in phase 6,
  and kept only if it improves the ranking.
- No FAISS for now. item-CF needs no vector search: the neighbors of every product are computed
  offline; at request time we only read the neighbors of the visitor's recent products and add their scores.
- A new retriever (for example two-tower) enters the system only if it adds value in the
  same-budget test: item-CF top 300 + new model, against item-CF alone with the same number of products.

## Why
The ranker cannot rescue an answer it never sees, so the retriever's job is to make the answer reach the list.
300 is a trade-off: a longer list lets more answers reach the ranker (0.8385 at 300, 0.8590 at 497),
but the ranker must score every candidate on every click, so latency grows.
item-CF is the strongest retriever measured, and the fair test shows ALS adds nothing.
Any added component must have a stated reason (CLAUDE.md); ALS and FAISS have none now.

## Consequences
- FAISS comes back only if a vector model (such as two-tower) enters the system.
- 300 must be checked when latency is measured in phase 9.
- Recall@10 falls for long inputs (0.45 for 1 product, 0.33 for 4+) while Recall@300 stays about 0.84:
  item-CF adds the scores of all input products with the same weight. Ordering the top is the ranker's job;
  closeness to the most recent product is a candidate ranker feature.
- ALS gets worse as inputs get longer (the mean of many vectors mixes them); a two-tower visitor tower
  built as a plain mean may have the same problem.
- The 20,000-case sample of 0020 could not be reproduced: `build_cases` returned rows in a random order,
  so `sample(seed=...)` picked different cases on each run. Fixed: rows are now sorted by session.
  Numbers from 0020 and from this decision must not be compared directly.
- "Input length" here counts distinct products (47% of cases have 1). The 36% in CLAUDE.md counts events.
