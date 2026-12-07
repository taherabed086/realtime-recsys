# 0032: Ranker version 4: session length features (tried, not kept)

- Status: accepted
- Date: 2026-12-07

## Problem
Group 4 of decision 0027 describes the session, not the candidate: how much did the visitor view?
item-CF gets weaker on long sessions (decision 0022: Recall@10 0.45 with 1 product, 0.33 with 4+).
A session feature has the same value for every candidate of a case, so with lambdarank it cannot change
the order alone; it can only help through interactions (for example "on long sessions rely more on cf_last").
The trees may already see the session length indirectly (cf_count, category_share), so the gain may be small or zero.

## Options considered
1. Number of distinct input products: same definition as the input length in 0022 /
   does not tell one view from five views of the same product.
2. Number of input events: sees repeated views / a visitor who reloads a page looks active.
3. Both: the gap between them is the number of repeated views, a sign of interest / one more feature.

## Decision
Option 3 was tried: `n_input_products` (distinct) and `n_input_events`.

Result on validation (all 83,288 cases, Recall@10 / NDCG@10): v3 0.5002 / 0.3056, v4 0.5011 / 0.3047.
Recall@10 +0.0009 and NDCG@10 -0.0009, both within the noise (about 0.001); the two features got 0% of the gain.

Final decision: the features are not kept. Version 3 (15 features) is the final feature set of phase 6
(`FINAL_FEATURES` in `realtime_recsys/ranker_features.py`). The code of version 4 stays for the ablation of phase 7.

## Why
They were tried because both are cheap and the gap between them could show interest.
They are not kept because they did not improve the ranking: the trees already see the session length
indirectly (for example through cf_count and category_share). Any added component needs a stated reason (CLAUDE.md),
and serving would compute two features for nothing.

## Consequences
- The four groups of decision 0027 have all been measured; the feature work of phase 6 is complete.
- From this run on, only the last two versions are trained (here v3 and v4); v1 and v2 were repeated
  exactly three times and their numbers are recorded in CLAUDE.md.
