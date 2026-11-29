# 0016: The first baseline is recent popularity, the second is co-visitation

- Status: accepted; the "recent days" part is superseded by 0017
- Date: 2026-11-15

## Problem
We need numbers that every later model must beat, measured with Recall@10 and NDCG@10
on the same validation cases.
Without them we cannot say whether a model is good or only looks good.

## Options considered
1. Popularity over all training days: one line of code; the same 10 products for everyone, and it ignores recent trends.
2. Popularity over the last days of training: also simple, follows current trends, and the number of days can be tuned on validation; still the same 10 products for everyone.
3. Popularity inside the category of the last viewed product: uses the visitor input; more complex, and closer to a real model than to a baseline.

We also discussed starting directly with item-based collaborative filtering (co-visitation).
It is the real competitor, but as the first step it would hide errors in the evaluation tools:
a strange number could come from the model or from the tools, and we could not tell which.

## Decision
Two baselines, in this order:
1. Recent popularity (option 2). Popularity over all days (option 1) is computed with it for comparison.
2. Co-visitation (item-based collaborative filtering): the real baseline to beat in phase 5.

## Why
Recent popularity is a few lines, so if its score looks wrong the problem is in the evaluation tools, not in the model.
It gives the floor of the task. The gap between it and co-visitation shows how much using the visitor input adds.
Co-visitation is the strongest simple method, so beating it means something.

## Consequences
We do not move to phase 5 before both numbers exist.
The "how many recent days" parameter is tuned on validation days (18-24 inputs, popularity counted on train days), never on test days.
Popularity returns the same list for every visitor, so it is not a candidate for the final service, only a reference.
