# 0037: Sequential transition features (version 5)

- Status: accepted
- Date: 2026-12-08

## Problem
After the test evaluation (decision 0036), the error analysis still showed 33.6% ranking misses: the answer is
among the 300 candidates but not in the top 10. item-CF only says that two products appear in the same session,
in any order and at any distance. A visitor moves step by step, and the strongest item-CF feature was the
similarity to the last product (cf_last), so "what do people view right after this product" may be missing.

## Options considered
A transition A -> B: in a session ordered by time, with repeats of the same product in a row merged, B comes right
after A. P(B | A) = transitions A -> B / all transitions from A, from the table days only (no leakage), top 500 per
product (`realtime_recsys/transitions.py`).
1. One feature, trans_last = P(candidate | last input product): simplest / ignores earlier products.
2. Two features, trans_last and trans_max (highest P(candidate | p) over the input products), the same pattern as
   cf_last and cf_max: covers a visitor going back to an earlier idea / one more feature.
3. Also use transitions to bring new candidates: could raise the retrieval ceiling (83.9%) / changes the retriever,
   so Recall@300 and the budget test (decision 0022) must be redone; much larger.

## Decision
Option 2, as features only (the retriever does not change). Accept only if validation Recall@10 rises by more than
the noise (about 0.002). Validation (`run_ranker.py`, MLflow "ranker"):

| | Recall@10 | NDCG@10 | trees |
|---|---|---|---|
| v3 | 0.5002 | 0.3056 | 319 |
| v5 = v3 + trans_last, trans_max | 0.5108 | 0.3153 | 444 |

Gain +0.0106 Recall@10, +0.0097 NDCG@10: accepted. FINAL_FEATURES = FEATURES_V5 (17 features).

## Why
The gain is about five times the noise and as large as the whole match group (+0.012). In v5, trans_max has 62% of
the gain and trans_last 10%, while cf_rank falls from 64% to 8%: the next-step signal is sharper than co-occurrence.

## Consequences
- The test-day number (decision 0036: Recall@10 0.5137, NDCG@10 0.3154) belongs to v3. The test days are used up,
  so v5 is NOT evaluated on them; its gain is a validation result, and documents must say so.
- Serving needs the transition table next to the neighbor table and the product table (built from days 1-24).
- `run_ablations.py` still removes only the cf, product and match groups.
- Option 3 (transitions as a candidate source) stays an idea for later.
