# 0027: Build the ranker features step by step

- Status: accepted
- Date: 2026-12-06

## Problem
The ranker sees only numbers (features) about each candidate. They must be computed by the same code
in training and in serving, where only three things exist at request time: the visitor's recent events
(Redis), the candidate, and tables computed in advance. We had to decide which features to build first.

Possible groups:
1. Retriever signals: rank in the item-CF list, summed item-CF score, highest similarity to any input product,
   similarity to the last input product, number of input products that have the candidate as a neighbor.
2. Product: popularity (views, carts, purchases), cart rate (carts / views), price, category, brand.
3. Visitor-candidate match: same category or brand as the last product, price compared with the mean price
   of the input products.
4. Session: number of input products.

Event-based product features (popularity, cart rate) are computed from the same days as the neighbor table
(days 1-10 for training, 1-17 for validation; decision 0024), otherwise leakage comes back.

## Options considered
1. All groups at once: strongest model first / if results are bad we cannot tell why,
   and if good we cannot tell which group helped.
2. Step by step: group 1, measure; add group 2, measure; then 3 and 4 / more steps, a little more time.
3. Group 1 only: fastest / likely leaves a large gain.

## Decision
Option 2. Version 1 uses group 1 only. Each next group is added only after the previous version is measured
on validation (Recall@10, NDCG@10), with both objectives (decision 0026).

## Why
The value of every group is known with numbers, bugs show up in a small set of features,
and the results form the ablation planned for phase 7.

## Consequences
- Version 1 answers a first question: is knowing the last product enough for the ranker to beat item-CF's order?
- Every version is recorded with its numbers, so the gain of each group can be reported.
- Feature code lives in `realtime_recsys/` and is shared by training and serving.
