# 0029: The ranker uses lambdarank

- Status: accepted
- Date: 2026-12-07

## Problem
Decision 0026 said we train the ranker with both `lambdarank` and `binary` and choose with numbers.
Version 1 (item-CF features only) has been measured.

## Options considered
Validation, all 83,288 cases, Recall@10 / NDCG@10 (item-CF order on the same candidates: 0.4249 / 0.2381):
1. `lambdarank`: 0.4426 / 0.2523 (50 trees). Best on both metrics, matches the task (order the candidates
   of each visitor, judged on the top 10) / the score is not a probability.
2. `binary`: 0.4322 / 0.2460 (19 trees). The score is a probability / clearly weaker.
3. Wait until version 2 features are measured: the order might change / every run trains twice.

The two objectives are measured on the same cases, so the gap of 0.0104 Recall@10 is far larger than
the noise of the difference (below 0.001).

## Decision
`lambdarank` is the ranker objective. `binary` stays in `run_ranker.py` for version 2 only, as a check,
and is removed after that.

## Why
It is better on both metrics, and the result agrees with how it learns: it compares the candidates
of one visitor together and focuses on the top of the list. Nothing in the project needs a probability.

## Consequences
- The ranker score is only good for ordering; business rules (phase 7) must work on the order, not on the score value.
- If `binary` beats `lambdarank` with version 2 features, this decision is reopened.
