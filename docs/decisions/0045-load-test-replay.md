# 0045: Load test traffic: replay real test-day sessions

- Status: accepted
- Date: 2026-12-08

## Problem
A load test is honest only if its requests look like real use. Costs differ by request: a popular product with 500
neighbors costs more than a rare product with 5, and a visitor with no events (popular list only) is almost free.
We had to choose what a simulated visitor does.

## Options considered
1. Replay real sessions from the test days: each simulated visitor takes a real session; for every event it sends
   `POST /events` then `GET /recommendations`, waiting 1-3 seconds between clicks: real products and session lengths,
   the full path (Redis write, read, model), what the project plan asks for / needs a small file of sessions.
2. Visitors with random products: simplest / random products are mostly rare with few neighbors, so requests are
   cheaper than real ones and the results look better than the truth.
3. Only `GET /recommendations` for fixed visitors: measures the main endpoint precisely / no Redis writes, no growing
   sessions; not what the store does.

## Decision
Option 1. The real gap between clicks (median 0.6 minutes) is shortened to 1-3 seconds; the load is set by the number
of simultaneous visitors.

## Why
It is the only option whose numbers can be trusted, and it is the replay the project plan promised.

## Consequences
- A replay file of test-day sessions (products and event types, in time order, at most 50 events as in decision 0041)
  is built from the data and kept in `data/` (not in git).
- Each simulated visitor gets a fresh visitor id, so visitors never share a Redis list.
- Shorter waits change how often a visitor asks, not what it asks.
