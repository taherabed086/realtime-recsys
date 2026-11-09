# 0012: The model input is all events before the first cart or purchase

- Status: superseded by 0015
- Date: 2026-11-07

## Problem
In a test session the model sees the first events and we check against a later cart or purchase (decision 0011).
We had to decide where to cut the session: how many events the model sees as input.

## Options considered
1. All events before the first cart or purchase: close to a visitor about to decide; simple; one test case per session.
2. Fixed input of the first 2 events: same input size for every session; ignores useful earlier clicks and wastes the events between the input and the answer.
3. A cut after every event: matches how the service updates after every click; many test cases per session, and they are not independent.

## Decision
Option 1. The input is every event of the session before its first cart or purchase.
The answer is that first cart or purchase and the product it is about.

## Why
It is the simplest rule that matches the real use: a visitor browses, we recommend, and we check what they do next.
It is also easy to test with hand-computed cases in pytest.

## Consequences
One test case per session. A session whose first event is already a cart or purchase has no input and is not used.
Still open: whether later carts or purchases in the same session also count as answers, or only the first one.
Option 3 can be added later as an extra analysis if needed.
