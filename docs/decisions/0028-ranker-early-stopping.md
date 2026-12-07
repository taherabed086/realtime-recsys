# 0028: Early stopping of the ranker on 10% of the training cases

- Status: accepted
- Date: 2026-12-07

## Problem
LightGBM adds trees one after another. Too few trees and the model has not learned enough;
too many and it memorizes the training examples. Early stopping watches the score on data the model
does not train on and stops when it no longer improves. We had to choose which data to watch.

## Options considered
1. A fixed number of trees, no watching: simplest / a guess, may be too few or too many.
2. Watch the validation cases: easy / the number of trees is chosen because it gives the best validation
   score, then that score is reported, so it is a little optimistic; item-CF got no such advantage.
3. Hold out 10% of the training cases (random, seed 42) for watching only: validation stays clean /
   about 10% fewer training cases.

## Decision
Option 3. 10% of the training cases (days 11-17, after dropping cases without the answer) are held out,
chosen at random by case with seed 42. Training stops when NDCG@10 on them has not improved for 50 trees.
LightGBM settings are the defaults in version 1 (no tuning).

## Why
Validation numbers must not be used to choose anything in a model; otherwise they are no longer an honest
measure, and the comparison with item-CF is not fair. The cost is small: about 64,000 training cases instead of 71,000.

## Consequences
- Validation (days 18-24) is used only to report results.
- The held-out cases come from the same days as training (11-17), so they say nothing about later days;
  that is the job of validation.
- The same watching metric (NDCG@10) is used for both objectives (decision 0026), so they stop the same way.
