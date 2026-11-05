# 0009: Fixed calendar weeks for the returning-users analysis

- Status: accepted
- Date: 2026-10-31

## Problem
To know how many test users the model has seen before, we must split October into weeks
and ask, for each week, how many of its users were active in an earlier week.
We needed a clear rule for what a "week" is.

## Options considered
1. Fixed calendar weeks (days 1-7, 8-14, 15-21, 22-28, 29-31): simple, one number per week; the last week has only 3 days, so it is not comparable.
2. Last 7 days as test, everything before as train: closest to the real temporal split and gives the test size directly; gives only one number, not a trend across weeks.
3. Rolling 7-day windows: no partial week; harder to read and to explain.

## Decision
Option 1: `week = (day - 1) // 7 + 1`.

## Why
It is the simplest rule and shows how the share of returning users grows across weeks.
The temporal split itself is a separate decision for phase 3.

## Consequences
Weeks 1-4 have 957,207 / 1,063,491 / 1,116,007 / 1,067,511 users. Week 5 has 500,129 users in only 3 days.
Returning share: 31.3% (week 2), 44.2% (week 3), 51.0% (week 4), 62.6% (week 5).
The share grows because later weeks have a longer past to appear in, so weeks must not be compared as equals.
About 37% of the users in week 5 are new, so cold start is a real problem for this project.
