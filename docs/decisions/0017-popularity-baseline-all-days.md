# 0017: The popularity baseline counts all events over all training days

- Status: accepted
- Date: 2026-11-29

## Problem
Decision 0016 chose recent popularity and left the number of days, and which events to count, to be measured.
We need one official popularity number that later models are compared with.

## Options considered
All measured on the 83,288 validation cases, counting on train days only (Recall@10 / NDCG@10).

| Days counted | view | cart + purchase | all events |
|---|---|---|---|
| last 1 | 0.0963 / 0.0481 | 0.0963 / 0.0487 | 0.0963 / 0.0482 |
| last 3 | 0.0963 / 0.0481 | 0.0963 / 0.0491 | 0.0963 / 0.0482 |
| last 7 | 0.0966 / 0.0482 | 0.0963 / 0.0491 | 0.0966 / 0.0484 |
| all 17 | 0.0966 / 0.0481 | 0.0963 / 0.0488 | 0.0966 / 0.0483 |

1. cart + purchase, last 7 days: highest NDCG (tied with last 3), counts what we try to predict; needs a number of days.
2. All events, last 7 days: highest Recall by a very small margin; needs a number of days.
3. All events, all training days: same Recall as option 2, nothing to tune; ignores recent trends.

## Decision
Option 3. Count all events over all training days.
The official validation numbers are Recall@10 = 0.0966 and NDCG@10 = 0.0483.

## Why
The differences between all options are tiny, so we take the simplest one.

## Consequences
This replaces the "recent days" part of 0016; the order of the two baselines stays.
Later models must beat Recall@10 = 0.0966 and NDCG@10 = 0.0483 on validation.
We did not check why the number of days makes so little difference.
For the final test, the counting follows 0013 (train on days 1-24).
