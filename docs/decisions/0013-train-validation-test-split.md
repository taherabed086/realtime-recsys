# 0013: Three-part temporal split: train, validation, test

- Status: accepted
- Date: 2026-11-07

## Problem
We need cut days between the past we learn from and the future we test on.
We also need a place to try settings (model parameters, input rules) without using the final test.
If we tune on the test period, our final numbers look better than they really are.

## Options considered
1. Two parts: train days 1-24, test days 25-31: simplest, numbers from phase 2 are ready; settings get tuned on the test itself.
2. Three parts: train days 1-17, validation days 18-24, test days 25-31: test stays clean for the final result; 17 days of training instead of 24.
3. Three parts for tuning, then retrain on days 1-24 for the final model: uses more data at the end; one extra step.

## Decision
Option 2 for all experiments, plus the retraining step of option 3 for the final model:
settings are chosen on validation (days 18-24), then the final model is retrained on days 1-24 and tested once on days 25-31.

## Why
It is the usual practice: validation is for choosing, test is for reporting once.
Retraining on days 1-24 gives the final model more recent data.

## Consequences
Every model is compared against the baselines on the same three parts and the same metrics.
The test period is not touched until the end of the experiments.
Phase 2 counted sessions only for days 25-31; the validation sessions (days 18-24) are not counted yet.
The split must be written as shared code in `realtime_recsys/`, so training and evaluation use the same cut days.
