# 0060: Demo store page design

- Status: accepted
- Date: 2026-12-10

## Problem
The store must show, in a few seconds and without explanation, that the
recommendations follow each click. Each element on the page needs a reason.

## Options considered
For what a visitor browses:
1. The 12 most popular products of a chosen category (categories sorted by
   popularity): lets a visitor try different stories (phones, then fridges).
   Needs a popularity column in the catalog.
2. The most popular products overall: almost all phones, a dull demo.
3. Random products: mostly rare ones without a category name.

Other elements proposed: a random visitor id with a "New visitor" button; a
model/popular badge on each recommendation; the response time and number of
events above the list; a log of the session's clicks; no purchase button;
"unknown" for missing values.

## Decision
- Browse: option 1. `catalog.py` adds `n_events` (all events of the product,
  days 1-24); 125 categories, 120 with at least 12 products; smartphones first.
- Two columns: browse on the left, the 10 recommendations on the right. Each
  product: brand, category, price, buttons View and Add to cart (events `view`
  and `cart`). Clicking a recommendation is a view too, so a visitor can walk
  from recommendation to recommendation.
- A random visitor id per browser session, and a "New visitor" button.
- Missing category or brand shown as "unknown".
- Not included (the student's choice, a simpler page): the source badge, the
  response time and event count, the session log, a purchase button. Each can be
  added later in a few lines.

## Why
A simple page where the only moving part is the recommendation list makes the
real-time behaviour obvious.

## Consequences
- The store calls only `POST /events` and `GET /recommendations/{visitor_id}`.
- The store reads `data/store/catalog.parquet` (decision 0059).

## Review after the browser test (2026-12-10)
The live store worked in a real browser through HTTPS and Caddy: clicks reach the
api and the list changes. Two follow-ups were considered and not done:
- Pictures from Amazon data (for example Amazon Reviews 2023): rejected. Amazon
  products are not REES46 products, so a picture matched by brand, category and
  price would show a different product; rebuilding on Amazon data would replace
  click sessions (view, cart, purchase to the second) with reviews, and the
  project is built on sessions.
- A clearer page (a compact list showing all 10, a "new" mark on items that
  entered after the last click, a "recently viewed" strip): postponed by the
  student's choice. Known limits for the README: no product names or pictures in
  the data, and only about 4 of the 10 recommendations fit on screen.
