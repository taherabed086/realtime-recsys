# 0034: Order of phase 7, and saved validation predictions

- Status: accepted
- Date: 2026-12-08

## Problem
Phase 7 has four pieces of work: error analysis and breakdowns (deferred from phase 4 and promised in 0011),
business rules, ablations, and the final evaluation on the test days. We had to choose their order.
Also, every analysis needs the top 10 of each validation case, and `run_ranker.py` takes 10-13 minutes.

## Options considered
Order:
1. Analysis, then rules, then ablations, then test: rules are chosen from measured failures; the test is used once at the end /
   rules wait for the analysis.
2. Rules first: quicker to a complete system / rules would be guesses without a measured reason.
3. Test early to see the "real" number: the test would then be used to steer choices and stop being an honest measure.

Predictions for the analyses:
1. Retrain for every analysis: no stored file / 10-13 minutes each time.
2. Save the validation predictions once to a parquet file in `data/` (not in git): analyses read it in seconds /
   the file must be rebuilt when the model changes.

## Decision
- Order: (a) error analysis and breakdowns, (b) business rules, (c) ablations, (d) final evaluation on the
  test days, once, on the final system. Ablations do not depend on the others and may move.
- `run_ranker.py` saves `data/processed/val_predictions.parquet`: one row per validation case with
  `user_session`, `input_items`, `answer`, the top 10 of item-CF and of the ranker (final features),
  and the position of the answer among the candidates in both orders (empty when the answer is not a candidate).

## Why
The analysis tells us where the system fails, so business rules get a measured reason. Rules change the final
list and may lower Recall@10, so their cost is measured too. The test days are touched once, at the end,
or they become a second validation set.

## Consequences
- The predictions file comes from one model; when features or settings change, `run_ranker.py` must be run again.
- The file is data, so it is never committed (the `data/` folder is in `.gitignore`).
