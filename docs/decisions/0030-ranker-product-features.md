# 0030: Ranker version 2: numeric product features as daily rates

- Status: accepted
- Date: 2026-12-07

## Problem
Version 2 adds product features (decision 0027): how often a product is viewed, added to the cart and
bought, its cart rate and its price. They are computed from the days of the neighbor table
(days 1-10 for training, 1-17 for validation; decision 0024). Two questions were open.

1. Counts grow with the number of days: a product viewed 100 times a day has 1,000 views in the 10-day
   training table and 1,700 in the 17-day validation table. The ranker would learn from numbers that
   mean something else at evaluation time.
2. Category and brand are names, not numbers: 624 category ids (never empty, one per product) and
   3,446 brands (empty in 14.3% of events).

Price changes for 30% of products during the month, but little: for 90% of products the highest price
is at most 17.5% above the lowest.

## Options considered
Counts:
1. Raw counts: simplest / do not mean the same thing in training and evaluation.
2. Daily rates (count / number of table days): simple, the same product gets the same value /
   assumes popularity is about stable across days.
3. Rank among products (for example top 5%): not affected by the number of days /
   harder to compute and explain, hides large gaps between products.

Category and brand:
1. Not in version 2; used in version 3 as a match with the visitor (same category or brand as the last
   product): simple, uses them for the relation visitor-candidate / loses "accessories are carted more than
   phones", partly covered by the cart rate.
2. As LightGBM categorical features: learns the behavior of each category and brand / 3,446 brands, most with
   few examples, risk of memorizing them; harder to explain.

## Decision
- Counts are daily rates: views, carts and purchases per day of the table.
- Version 2 features: `views_per_day`, `carts_per_day`, `purchases_per_day`,
  `cart_rate` = (carts + purchases) / views (empty when there are no views), `price` = median price in the table days.
- Category and brand are not features in version 2; they come in version 3 as matches with the visitor.

## Why
Daily rates fix the 10-day versus 17-day problem in the simplest way; the cart rate and the price do not
grow with the number of days. Matching category and brand with the visitor is closer to our task than
learning each brand alone, and avoids memorizing thousands of brands.

## Consequences
- Product features are computed by one function from the table events, used for training, validation and serving.
- Raw category and brand features can be tried later, with a measured reason.
- If popularity changes a lot across days (for example sales days), daily rates over many days hide it;
  recent-days features can be tried later.
