# 0011: The correct answer is a cart or purchase event

- Status: accepted
- Date: 2026-11-07

## Problem
Each test session gives the model its first events, and we check against a later event.
We had to decide which event types count as the correct answer. Without this, Recall@10 is not defined.

## Options considered
1. Any later event (view, cart, purchase): 1,281,400 test sessions; 96% of events are views, and a view can be simple curiosity.
2. Cart or purchase: 181,586 test sessions; a clear sign of intent; mixes two events of different strength.
3. Purchase only: 129,468 test sessions; the strongest signal and closest to the business goal; fewer sessions.

## Decision
Option 2 is the main answer. Option 3 (purchase only) is reported next to it as a secondary metric, using the same code with a different filter.

## Why
A click alone does not mean the visitor wants the product, but adding to the cart or buying does.
Every option has more than 100,000 sessions, so the number of sessions is not the problem; the signal strength is.
Reporting purchase only too costs nothing and shows if the model ranking changes between the two.

## Consequences
Every results table has two numbers per metric: cart or purchase, and purchase only.
Still open: the product in the answer may already appear in the session input (for example, viewed then bought).
Whether to remove such products is a separate decision for phase 3.
