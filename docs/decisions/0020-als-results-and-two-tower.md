# 0020: ALS results, and the next model is a two-tower network

- Status: accepted
- Date: 2026-12-04

## Problem
Decision 0019 set ALS up, with the goal to beat item-CF (Recall@10 = 0.4242).
We tuned ALS and measured it. We must decide what to do with the result and which method comes next.

## Options considered

### Measurements (validation days, 20,000 random cases with a fixed seed; visitor vector by dot product)

| Setting | Recall@10 | NDCG@10 | Recall@300 |
|---|---|---|---|
| 64 factors, regularization 0.01, weights 1/3/5 (reference) | 0.2337 | 0.1378 | 0.5700 |
| cells clipped at 9 | 0.2767 | 0.1640 | 0.5924 |
| equal weights 1/1/1 | 0.2710 | 0.1599 | 0.5882 |
| 128 factors | 0.2630 | 0.1525 | 0.6540 |
| regularization 0.1 | 0.2386 | 0.1405 | 0.5811 |
| clip 9 + 128 factors + regularization 0.1 | 0.2888 | 0.1639 | 0.6120 |
| item-CF, same cases | 0.4222 | 0.2367 | 0.8434 |

On all 83,288 cases, before tuning: ALS with cosine closeness gave 0.1380 / 0.0777 / 0.4853 (Recall@10 / NDCG@10 / Recall@300); with dot product 0.2364 / 0.1377 / 0.5736.
Popularity gave 0.0995 / 0.0512 / 0.4422 and item-CF 0.4242 / 0.2378 / 0.8403.

Union test (20,000 cases): item-CF finds the answer in its 300 products in 84.34% of the cases;
item-CF and ALS together (about 497 products) find it in 86.47%; 2.14% are found only by ALS.
We did not measure item-CF alone with 497 products, so this does not show that ALS adds value.

### What next
1. Tune ALS more (for example 256 factors): small expected gain, unknown.
2. Two-tower network in PyTorch: trained on the real task (viewed products to the product added to the cart); part of the plan, written by the student; harder, PyTorch must be installed and tested with the GPU.
3. Item2vec: simple; may behave like ALS.
4. EASE: the item x item table has about 21 billion cells, so it would be limited to the most popular products.
5. Improve item-CF: cheap and the strongest so far; gives no vectors for FAISS.

## Decision
- ALS settings are fixed to the best measured ones: cells clipped at 9, 128 factors, regularization 0.1, dot product closeness, weights 1/3/5. They become the defaults in `realtime_recsys/als.py`.
- ALS did not reach the goal of 0019. item-CF stays the strongest retriever so far.
- The next method is option 2, the two-tower network. The goal is Recall@10 above 0.4242 on validation.

## Why
The differences are large enough to trust (the error of a 20,000-case sample is about 0.003).
The two-tower network is trained on the same task we measure, and it is the model the student wants to write.

## Consequences
Equal weights were as good as 1/3/5 once big cells are clipped; the weights were not tuned further.
Cosine closeness was worse than dot product, because the test rewards popular products.
The two-tower network is trained on a GPU; on the student's desktop with an RTX 5070.
There is no guarantee that it beats item-CF; if it does not, item-CF stays the retriever and this is reported as a result.
