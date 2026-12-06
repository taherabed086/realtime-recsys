# 0025: Shape of the ranker training examples

- Status: accepted
- Date: 2026-12-06

## Problem
Each case (decision 0024: days 11-17, neighbor table from days 1-10) becomes one row per candidate
from `candidates()`, with label 1 for the answer and 0 for the others. The ranker learns to give
the answer a higher score than the other rows of the same case. Two questions were open:
what to do with cases whose answer is not among the candidates, and how many wrong candidates to keep.

Measured on days 11-17: 86,658 cases; the answer is among the 300 candidates in 81.9% of them;
25,273,686 candidate rows in total (291.6 per case on average).

## Options considered
Cases without the answer among the candidates (18.1%):
1. Drop them from training: no impossible examples / 18% fewer cases.
2. Keep them: all data / rows with label 0 only; depending on the training method they are ignored
   or only teach "everything is wrong".

Wrong candidates per case:
1. All of them (about 300): same list as in serving, no new setting / about 21 million rows, slower training.
2. A random sample (for example 50): faster / differs from serving; random wrong candidates are mostly easy ones.
3. Only the top N of item-CF: focuses on hard candidates / the ranker never sees later candidates in training.

## Decision
- Cases without the answer among the candidates are dropped from training only.
- All candidates of a case are kept.

## Why
A case without the answer has no correct row, so it cannot teach which candidate is better.
Keeping all candidates is the simplest choice and gives the ranker exactly the lists it will see in serving.

## Consequences
- Evaluation keeps every case: a case whose answer is not among the candidates counts as a miss.
  Dropping such cases from evaluation would make Recall look better than it is.
- About 71,000 training cases and 21 million rows; memory (16 GB) and training time must be checked.
  If they are a problem, we move to sampling, with the measured reason.
