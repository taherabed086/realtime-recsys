# 0059: The store reads its own product catalog (ids from the api, details from the catalog)

- Status: accepted
- Date: 2026-12-10

## Problem
The api returns product_id, score and source for each recommendation. The store
must show the category by name (for example `electronics.smartphone`), the brand
and the price. The model files hold the category only as a number
(`category_id`); the text (`category_code`) is in the clean events only.

## Options considered
1. A catalog file for the store (`catalog.parquet`: product_id, category_code,
   brand, price), built by a small script from the clean events; the store reads
   it and adds the details to the ids (hydration). The usual pattern: the
   recommender returns ids, the front end gets details from the catalog. The api
   does not change. Costs a new file (sent with `scp` like the models) and a
   script.
2. The api adds details to each item, plus an endpoint to browse the catalog: a
   simpler store, but the api contract changes, the api becomes responsible for
   display, the artifacts must be re-exported, and every response is larger.
3. Only what the model files hold (brand, price, category as a number): no work,
   but a page a visitor cannot read.

## Decision
Option 1. `realtime_recsys/catalog.py` writes `data/store/catalog.parquet` from
days 1-24 (the days of the serving tables): per product the most frequent
non-null category_code and brand (ties: smallest value, so runs are identical)
and the median price.

## Why
It matches how real systems split the work: the recommender knows nothing about
display. The api we tested and measured stays as it is.

## Consequences
- 156,383 products, the same set as `models/products.parquet`; 668 KB.
- 44.3% of products have a category name and 73.7% a brand; among the 100 most
  popular, 92 have a category and all have a brand. The store needs a placeholder
  for unknown values.
- `data/` is outside git and outside the api image; the store container mounts
  `data/store` read-only. The file is copied to the server by hand, like models/.
