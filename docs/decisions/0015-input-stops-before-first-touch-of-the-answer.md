# 0015: The input stops before the first event of the answer product

- Status: accepted
- Date: 2026-11-09

## Problem
Decisions 0012 and 0014 made the input every event before the first cart or purchase, and the answer the product of that cart or purchase.
On the validation days (18-24), 230,024 sessions have such an input, and in 229,740 of them (99.88%) the answer product is already in the input:
a visitor opens a product page before adding the product to the cart. A model that repeats the last viewed products would almost always win,
and if seen products are hidden from the recommendations, only 284 sessions could ever succeed. The test would not tell models apart.

## Options considered
1. Cut the input before the first event on the answer product: the answer can never be in the input; the input is always the start of the session, as the service sees it; 83,288 validation sessions remain and the inputs are short.
2. Keep the input of 0012 and 0014: most sessions, but the test is almost trivial.
3. Keep every event before the cart but remove the events of the answer product: 93,128 sessions and longer inputs; the input then holds events from after the visitor reached the answer product, which is not what the service sees at request time.

## Decision
Option 1. The answer is the product of the first cart or purchase of the session (as in 0014).
The input is every event of the session before the first event on that product (a view, cart or purchase).
A session whose first event is already on the answer product has no input and is not used.

## Why
It matches the service: the input is a prefix of the click stream, in order, and the answer is a product the visitor has not touched yet.
It makes the test a real discovery task, and the answer is never in the input by construction.

## Consequences
About 83,288 of 231,237 validation sessions with an answer remain (36%). The other 64% start on the answer product, so there is nothing to personalize from.
The inputs are short: the position of the first touch has a mean of 1.47 events and a median of 0.
Seen products do not need to be hidden from the recommendations for the evaluation; the service itself can still skip them.
The test period (days 25-31) has not been counted with this definition yet.
Decisions 0012 and 0014 are superseded by this one. Decisions 0010 (the session is the test unit) and 0011 (cart or purchase) still hold.
Option 3 can be added later as an extra analysis.
