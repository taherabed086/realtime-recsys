# 0035: No category-diversity rule for now

- Status: accepted
- Date: 2026-12-08

## Problem
The error analysis (decision 0034, step a) showed that a ranker top 10 holds about 1.25 categories:
nearly every list comes from one category. A store owner may want some variety (accessories, discovery).
A business rule can force it, but every place given to another category is taken from the ranker,
so we needed to know the price before deciding.

## Options considered
1. Hard rule (a fixed number of places per category): strong variety / large, rigid cost.
2. Soft rule `diversify` in `realtime_recsys/rules.py`: keep the first 10 - n ranker products, and give
   n places to the best-ranked products from a category other than the first product's, only if the list
   does not already have them. Measured on validation (83,288 cases, `run_rules.py`, MLflow "rules"):

   | | Recall@10 | NDCG@10 | categories per top 10 | lists changed |
   |---|---|---|---|---|
   | ranker, no rule | 0.5002 | 0.3056 | 1.25 | 0% |
   | rule, 1 place | 0.4947 | 0.3040 | 1.70 | 45.2% |
   | rule, 2 places | 0.4881 | 0.3020 | 1.95 | 53.8% |

3. No rule: keep the ranker order.

## Decision
No diversity rule for now (option 3). The function, its tests and the measurement script stay in the project.

## Why
- The cost is real and measured: 1 place costs 0.0055 Recall@10 (about half of the v3 gain over v2),
  2 places cost 0.0121. The second place costs more than the first and adds less variety.
- The benefit cannot be measured offline. Our answer is the product put in the cart, and 84.4% of answers
  share the category of the last input product, so the metric sees the cost of variety and not its value.
  Only an A/B test with real visitors could show the value, and we do not have one.
- Project rule: any added component must have a stated reason we can show.

## Consequences
- Serving returns the ranker top 10 as it is.
- If variety is wanted later (for example in the demo), `diversify(..., other_slots=1)` is ready and its
  price is known: -0.0055 Recall@10 for +0.45 categories per list.
- `val_predictions.parquet` now also stores `ranker_top50`, so other rules can be measured without retraining.
