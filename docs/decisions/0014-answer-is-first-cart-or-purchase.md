# 0014: The answer of a test session is only its first cart or purchase

- Status: superseded by 0015 (the answer rule stays; the input rule changed)
- Date: 2026-11-09

## Problem
Decision 0012 says the model input is every event before the first cart or purchase.
It left open if later carts or purchases of the same session also count as correct answers.
Recall@10 and NDCG@10 need one clear definition of the correct answer.

## Options considered
1. Only the first cart or purchase: one answer per session, so metrics and hand-computed tests are simple; later events of the session are ignored.
2. All carts and purchases after the input: closer to everything the visitor did; the visitor chose the later products after a decision the model never saw, so they are harder to predict, and the metrics are more complex.

## Decision
Option 1. The answer is the product of the first cart or purchase event of the session.

## Why
It is the simplest rule, it matches the input rule of 0012 (the input stops where the answer starts),
and each test session has exactly one correct product.

## Consequences
Recall@10 is 1 if the answer is in the 10 recommendations and 0 if not. NDCG@10 is 1/log2(rank+1) if it is in the list.
The metric functions still accept several correct products, so option 2 can be added later as an extra analysis.
Still open: the answer product may already be in the input (a visitor views a product, then adds it to the cart).
We will count how often this happens before deciding what to do.
