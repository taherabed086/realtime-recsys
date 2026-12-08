# 0039: Fallback when the ranker has fewer than 10 products

- Status: accepted
- Date: 2026-12-08

## Problem
The service must always return 10 products, but the ranker cannot when (1) a visitor has no events yet (the first
page of every visitor of the demo store), or (2) the visitor's products have no neighbors or too few (for example a
product not seen in days 1-24). On validation, 0.31% of the cases have no candidate and 0.38% fewer than 10.
Evaluation skipped nothing (those cases counted as misses), but a store page cannot be empty.

## Options considered
1. Fill the free places with the most popular products of days 1-24, without products the visitor already saw:
   simple, the popularity baseline already measured (decision 0017, Recall@10 about 0.10), and what `recommend()`
   in item-CF already does / the same list for every new visitor, mostly phones.
2. Return a short or empty list: invents nothing / an empty first page for every visitor.
3. Popular products in the category of the last clicked product, then global popularity: closer to the visitor in
   case 2 / unmeasured extra logic, and no help for a visitor with no events (case 1).

## Decision
Option 1. Each recommendation carries `source`: "ranker" or "popular".

## Why
Simplest, with a known quality, and case 2 (where option 3 could help) is under 0.4% of the cases.

## Consequences
- The export also saves the 1,000 most popular products of days 1-24 (`popular_items`, all event types).
- Monitoring (phase 10) can count how often the fallback is used, from `source`.
