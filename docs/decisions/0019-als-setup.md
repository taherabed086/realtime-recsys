# 0019: How the ALS model is set up

- Status: accepted
- Date: 2026-12-03

## Problem
Phase 5 trains a model that learns a vector for each product. We must decide which tool trains it,
what a row of the interaction table is, how events are weighted, and how we validate.

## Options considered

### Tool
1. The `implicit` library: made for this, trains in minutes, a few lines; hides the math. Version 0.7.3 installs in our environment.
2. Write it in PyTorch: we understand everything; much more work, PyTorch is not installed, and ALS is not a gradient method.
3. Spark MLlib: common in big companies; heavy for our data and complex to set up.

### What is a row of the table
1. A user: more history per row; a new visitor has no history.
2. A session: matches the test unit (decision 0010) and the real service, where the visitor is known by the current clicks.

### Event weights
1. Equal weights: simplest; a purchase counts like a passing view.
2. view 1, cart 3, purchase 5: follows the project plan; the numbers are a guess, not measured.
3. Tune several sets on validation: measured; longer training time.

### Validation
1. One temporal split (train 1-17, validation 18-24): 83,288 validation cases; fast.
2. Rolling temporal folds: more stable numbers; each fold needs a new training. Random cross-validation is not used: it would let the model learn from later days.

## Decision
1. `implicit`.
2. A row is a session.
3. view 1, cart 3, purchase 5. Equal weights are tried for comparison; tuning is opened if the difference is large.
4. One temporal split, as in 0013.

## Why
Each is the simplest option that answers the question. PyTorch is kept for the two-tower model, only if ALS is not enough.

## Consequences
ALS must beat item-CF on validation: Recall@10 = 0.4242, NDCG@10 = 0.2378 (decision 0018).
Training uses days 1-17 only.
Not decided yet: how the visitor vector is built from the input items at request time, and the number of factors.
