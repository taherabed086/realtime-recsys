# 0048: Definition of capacity: GET p99 under 100 ms with no failures

- Status: accepted
- Date: 2026-12-10

## Problem
The first ramp (decision 0047 limits, 10 to 200 simulated visitors) never failed: at 200 visitors the service answered
181 requests per second with GET /recommendations p99 39 ms and the CPU at 63%. To push further and publish a maximum,
"the service holds" needed a precise meaning; otherwise any number can be claimed.

## Options considered
1. GET /recommendations p99 under 100 ms, no failed request: below about 100 ms a reply feels immediate after a
   click, and it is a common target for recommendation services (a widespread practice, not a formal standard).
2. GET p99 under 50 ms, no failure: a stronger number in the README / a lower capacity.

## Decision
Option 1. Capacity = the highest total requests per second (POST /events + GET /recommendations) at which
GET /recommendations p99 stays under 100 ms and no request fails, under the decision 0047 limits.

## Why
It matches what a visitor of the store feels, and it is a target that engineers recognise.

## Consequences
- The ramp continues above 200 visitors until GET p99 passes 100 ms or requests fail.
- Locust runs as one process on the same machine; its CPU is watched, so that its own limit is not taken for the
  service's.
