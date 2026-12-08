# 0041: What the service keeps per visitor: last 50 events, 30-minute sessions

- Status: accepted
- Date: 2026-12-08

## Problem
The ranker was trained on sessions: the input was every event of one visit before the answer. The service keeps the
visitor's events (decision 0040), so we had to choose how many to keep and when a visit ends. Without a limit, one
visitor or a bot clicking thousands of times fills the memory and slows the features (they loop over the input).
Without an end, a visit tomorrow is mixed with today's, unlike the training sessions.
Measured on validation days: events per session p50 2, p90 10, p99 31, more than 50 in 0.25% of sessions;
minutes between two events of a session p50 0.6, p90 2.3, p99 13.7, more than 30 minutes in 0.52% of the gaps.

## Options considered
How many events:
1. Last 20: lighter / cuts about 5% of the sessions, unlike training.
2. Last 50: keeps 99.75% of the sessions whole, as in training, with a safe upper bound.
3. No limit: matches training fully / no protection against outliers.

When a visit ends:
1. After 30 minutes without activity (Redis EXPIRE, reset by every event): the usual web-analytics definition of a
   session, 99.5% of the in-session gaps are shorter, memory cleans itself / a rare long pause splits a session.
2. Keep 24 hours: mixes different visits in one list, unlike the training data.
3. The store sends a session id: exact / a burden on the store, which keeps no state (decision 0040).

## Decision
Keep the last 50 events of a visitor; the list expires 30 minutes after the visitor's last event.

## Why
Both numbers come from the measured sessions and make what the model sees in serving look like what it saw in training.

## Consequences
- An in-memory store with the same rules is used in tests; the Redis store must behave the same way.
- Every event type (view, cart, purchase) is kept, as in the training input; the products are given to the
  Recommender oldest first.
