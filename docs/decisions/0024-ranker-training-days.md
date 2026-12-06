# 0024: Ranker training examples come from days the neighbor table has not seen

- Status: accepted
- Date: 2026-12-06

## Problem
The ranker learns from examples: a visitor, the 300 candidates from item-CF (decision 0022),
and which candidate is the answer. The item-CF neighbor table is computed from days 1-17.
If the ranker examples also come from days 1-17, each example's own session helped build the table:
the pair (viewed product, answer) is already counted in the similarity. item-CF then looks better
on training examples than it really is, and the ranker learns to trust its score too much.
On validation and in serving the table has never seen the session, so the ranker does worse. This is leakage.

## Options considered
1. Same days (table 1-17, ranker examples 1-17): simplest, most examples / leakage, training results too optimistic.
2. Split the train days (table 1-10, ranker examples 11-17; for validation the table is rebuilt from 1-17):
   no leakage, validation stays clean, common in industry / fewer examples; the table used in training
   (10 days) is weaker than the one used in evaluation (17 days).
3. Train the ranker on validation days (table 1-17, examples 18-24): no leakage, strong table /
   no clean days left to tune the ranker without touching the test days.

## Decision
Option 2.
- Training: neighbor table from days 1-10; ranker examples (cases built by `build_cases`) from days 11-17.
- Validation: neighbor table from days 1-17; cases from days 18-24, as for every model so far.
- Test days 25-31 stay untouched until the final evaluation.

## Why
Every training example comes from days the neighbor table has not seen, as in serving.
The validation days stay clean, so the ranker is compared with item-CF alone on the same cases.

## Consequences
- Features must mean the same thing with a 10-day table and a 17-day table. A table built from more days
  gives different raw similarity scores, so features that depend on the size of the scores may shift.
  Prefer features that compare candidates with each other (for example the rank of a candidate
  in the item-CF list) and check the shift when the features are chosen.
- The day boundaries (1-10 / 11-17) are a starting point, not tuned.
- Cases whose answer is not among the 300 candidates teach the ranker nothing about the answer;
  how to handle them is a separate decision.
