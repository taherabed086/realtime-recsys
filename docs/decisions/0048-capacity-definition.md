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

## Result (2026-12-10)
Replay load test (decisions 0045-0047: Locust in Docker, api limited to 1 CPU and 2 GB, 2 minutes per level,
statistics reset after the visitors have started; no request failed at any level):

| visitors | requests/s | GET p50 | GET p95 | GET p99 | POST p99 | api CPU | under 100 ms? |
|---|---|---|---|---|---|---|---|
| 10 | 9.3 | 5 | 8 | 14 | 4 | 2% | yes |
| 50 | 45.0 | 5 | 8 | 11 | 6 | 21% | yes |
| 100 | 90.2 | 5 | 9 | 14 | 7 | 32% | yes |
| 200 | 180.5 | 5 | 11 | 39 | 23 | 63% | yes |
| 225 | 203.5 | 5 | 16 | 78 | 44 | 69% | yes |
| 250 | 226.7 | 5 | 19 | 66 | 42 | 88% | yes |
| 275 | 248.4 | 6 | 41 | 100 | 66 | 90% | no (at the limit) |
| 300 | 266.9 | 9 | 91 | 250 | 89 | 98% | no |
| 400 | 306.4 | 240 | 420 | 480 | 300 | 98% | no |
| 600 | 317.5 | 1000 | 1200 | 1300 | 760 | 99% | no |
| 800 | 310.6 | 1900 | 2200 | 2300 | 1300 | 100% | no |

(milliseconds). Capacity = about 227 requests/s (250 visitors), GET p99 66 ms; one click is two requests, so about
113 clicks per second. Saturation at about 310 requests/s (about 3.2 ms of CPU per request); beyond it requests queue
and latency grows with the load, none is refused. Locust used about 20% of a CPU, so the limit is the service's.
Each level ran once: p99 is noisy (225 visitors gave 78 ms, 250 gave 66 ms), so the capacity is about 230 requests/s,
not an exact figure.

## Consequences
- The ramp continues above 200 visitors until GET p99 passes 100 ms or requests fail.
- Locust runs as one process on the same machine; its CPU is watched, so that its own limit is not taken for the
  service's.
