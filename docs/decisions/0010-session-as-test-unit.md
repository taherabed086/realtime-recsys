# 0010: The session is the unit of the test set

- Status: accepted
- Date: 2026-11-05

## Problem
We need to decide what one test case is. The service builds the visitor representation at request time
from the visitor's most recent clicks, so it must work for a visitor with no earlier history.
A test set that only keeps users with history before the cut would not match how the service is used.

## Options considered
1. User with history in the train period: simple and easy to explain; drops all new visitors (45% of test-period users) and ignores that the service works from the current session.
2. Session with at least 2 events in the test period: matches the real use (first clicks as input, later cart or purchase as the answer); needs the session column and a rule for sessions that cross the cut.
3. Every single event as a test case: biggest number of cases; cases from one session are not independent, and early events have almost no input.

## Decision
Option 2. A test case is a session in days 25-31 with at least 2 events. The first events are the input;
a cart or purchase after the first event is the answer. New and returning visitors are both included.

## Why
It is the closest simulation of the real service: next-click prediction from the current session.
It keeps new visitors, who are about a third of the test sessions.

## Consequences
Test period (days 25-31) has 2,004,105 sessions, 1,281,400 of them with 2+ events:
408,225 from new visitors and 873,175 from returning ones.
181,586 have a cart or purchase after the first event, and 129,468 have a purchase after the first event.
That is enough for stable metrics even with the strictest definition.
Sessions that cross midnight between day 24 and 25 are cut at day 25 and ignored (rare).
Still open for phase 3: which event counts as the answer (cart or purchase, or purchase only),
and whether to require a minimum number of earlier events per session.
For a returning user, history from the train period can be added later as an extra feature.
