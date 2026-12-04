# 0019: How the ALS model is set up

- Status: accepted; the weights, the number of factors and the closeness measure are updated by 0020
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

### Where is the visitor?
1. The mean of the vectors of the viewed products: simplest, fast, fits one FAISS query; all products count the same.
2. Solve the ALS equation for the visitor with the weights of the events: more exact; slower on every request and more complex.
3. Neighbors of each viewed product, then add them: close to item-CF; no single visitor vector, so it does not fit FAISS.

### Number of factors (numbers per product)
1. 64: a common starting value; fast.
2. Tune several values on validation: measured; longer.

## Decision
5. The visitor vector is the mean of the vectors of the products in the input (option 1).
6. 64 factors, not tuned yet.
1. `implicit`.
2. A row is a session.
3. view 1, cart 3, purchase 5. Equal weights are tried for comparison; tuning is opened if the difference is large.
4. One temporal split, as in 0013.

## Why
Each is the simplest option that answers the question. PyTorch is kept for the two-tower model, only if ALS is not enough.

## Consequences
ALS must beat item-CF on validation: Recall@10 = 0.4242, NDCG@10 = 0.2378 (decision 0018).
Training uses days 1-17 only.
Option 2 for the visitor vector can be measured later.
