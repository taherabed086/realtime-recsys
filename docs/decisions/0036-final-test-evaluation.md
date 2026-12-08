# 0036: Final evaluation on the test days

- Status: accepted
- Date: 2026-12-08

## Problem
Step d of decision 0034: measure the final system once on the test days (25-31). The ranker measured on
validation was trained on cases of days 11-17 with tables from days 1-10. We had to choose which model
the test number describes.

## Options considered
1. Shift everything by 7 days and retrain with the same recipe: training cases from days 18-24 with tables
   from days 1-17; test cases from days 25-31 with tables from days 1-24. The model is the one we will serve /
   this exact model was never seen on validation (only its recipe was).
2. Keep the validated model (cases 11-17) and only refresh the tables to days 1-24: exactly the measured model /
   a week older, and not the model that will be served.
3. Freeze everything (old model, tables from days 1-17): nothing changes / unrealistic, measures staleness more
   than quality.

## Decision
Option 1. `realtime_recsys/run_test.py` runs once, on a committed tree, and logs to MLflow experiment "test".
On the same test cases it reports: popularity and item-CF (the baselines, decisions 0017 and 0018, from days 1-24),
item-CF order on the ranker candidates, the final ranker (FINAL_FEATURES, lambdarank, early stopping on 10% of
the training cases), and the same for purchase-only answers.

## Why
Validation chose a recipe (features, objective, stopping rule, candidates), not one set of trees. A real system
retrains with its recipe on the newest data, and the test number should describe the model visitors will get.

## Consequences
- Nothing is changed after the test number is seen; if it is disappointing, it is reported as it is.
- The test days are used up: any later change is measured on validation, not on the test.
- Phase 8 serves a model trained with this same recipe (training cases 18-24, tables 1-17; at serving time the
  tables come from days 1-24).
