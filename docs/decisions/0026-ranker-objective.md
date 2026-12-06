# 0026: Try both LightGBM objectives: lambdarank and binary

- Status: accepted
- Date: 2026-12-06

## Problem
LightGBM can learn from the ranker rows (decision 0025) in two ways, and each one understands the task differently.
We measure the ranker by Recall@10 and NDCG@10 inside each case, so only the order of the rows of a case matters.

## Options considered
1. `binary`: looks at each row alone and asks "is this candidate the answer?".
   Simplest, the score is a probability / does not know that rows form cases; it spends effort on making
   every score right, even for an answer that is already at the top of its case.
2. `lambdarank`: looks at the rows of one case together and compares pairs (answer against a wrong candidate).
   Each pair is weighted by how much NDCG would change if the two were swapped, so it focuses on the top
   of the list. It learns what we measure; common for ranking in industry / needs the group size of every case;
   the score is not a probability and is only good for ordering.
3. Try both and compare on validation: an answer based on measurement / two trainings on the same data and features.

## Decision
Option 3. Train with `lambdarank` and with `binary` on the same rows and features, and compare them on the
validation cases (Recall@10, NDCG@10), against item-CF alone.

## Why
`lambdarank` matches the task, but switching the objective is about one line,
so measuring both is cheap and gives a real answer instead of a belief.

## Consequences
- The training code must keep the rows of each case together and pass the group sizes (for `lambdarank`).
- Both models use the same features and the same evaluation code; only the objective changes.
- If the two are close, we prefer the simpler one to explain; the choice is recorded with the numbers.
