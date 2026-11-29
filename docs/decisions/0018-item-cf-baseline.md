# 0018: How the item-CF baseline works

- Status: accepted
- Date: 2026-11-29

## Problem
The second baseline, item-based collaborative filtering (item-CF), recommends products similar to what the visitor viewed.
We need to define "together", how to use several input products, and what to do when we find fewer than 10 products.

## Options considered

### When are two products "together"?
1. Same session: simplest, matches the test unit; long sessions create many pairs, some weakly related.
2. Close to each other inside a session: stronger relation and fewer pairs; one more number to choose.
3. Same user, across days: more data; mixes unrelated interests and creates many more pairs.

### The visitor viewed several products
1. Use only the last product: simplest, follows the current interest; ignores the rest of the input.
2. Add the counts of all input products: uses the whole input, nothing to tune; old and new products count the same.
3. Add the counts with more weight on recent products: uses the input and prefers recent interest; weights must be chosen.

### Fewer than 10 products found
1. Leave the list short: measures the model alone; the store would show an incomplete list.
2. Fill with popular products, without duplicates: always 10, little code; the final score mixes two models.
3. Fill with popular products of the same category: closer to the visitor; more complex, and 31.8% of events have no category_code.

### May products already in the input be recommended?
1. Remove them: the answer is never in the input (decision 0015), so every freed place can only help; a real store would not remind the visitor of what they liked.
2. Keep them: may be useful in a real store; in this evaluation these places can never be correct.

### Which events make pairs?
1. All events: simplest and the most data; a passing view counts like a purchase.
2. Views only: measures "viewed together" exactly; ignores purchases without a recorded view.
3. Carts and purchases only: strong relation; these events are about 4% of the data, so few pairs.

### How similar are two products?
1. Raw count of shared sessions: simplest; popular products look similar to everything.
2. Cosine: shared sessions / sqrt(sessions of a x sessions of b): the common form of item-CF; lowers the advantage of popular products.

## Decision
Similarity is cosine (option 2). The 100 most similar products are kept for each product.
All event types make pairs.
0. Products already in the input are removed from the recommendations, in this evaluation, for both baselines.
1. Together = in the same session.
2. Add the counts of all input products.
3. Fill the empty places with the popularity list (decision 0017), without duplicates.

## Why
Each is a simple option that needs no extra number to tune.
Filling after the found products does not change their ranks, so it cannot lower Recall@10 or NDCG@10.

## Consequences
Code: `realtime_recsys/item_cf.py`. Train has about 119 million pairs, so they are computed in chunks.
The number 100 was not tuned.

Validation results (83,288 cases, input products removed):

| Model | Recall@10 | NDCG@10 |
|---|---|---|
| popularity | 0.0995 | 0.0512 |
| item-CF, all input products | 0.4242 | 0.2378 |
| item-CF, last product only | 0.4160 | 0.2391 |

These popularity numbers replace the ones in 0017.
Checked: 9 of the 83,288 cases have a session that also appears in train, and no case has the answer in its input.
Whether the final service shows already viewed products is decided in the serving phase.