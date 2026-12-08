# 0040: API design: separate event and recommendation endpoints

- Status: accepted
- Date: 2026-12-08

## Problem
On every click in the store two things must happen: the event must be recorded, so the service knows what the
visitor saw, and 10 new recommendations must come back. We had to choose how the store talks to the API.

## Options considered
1. One stateless endpoint, `POST /recommendations` with all the visitor's products in every request: simplest,
   no Redis / the store keeps the history; another device or client loses it; drops the project's idea of
   visitor state kept in the service (Redis).
2. Two endpoints: `POST /events` ({visitor_id, product_id, event_type}) writes to Redis;
   `GET /recommendations/{visitor_id}` reads the visitor's recent events from Redis and returns 10 products:
   the common industry pattern (event collection separate from serving); any client sees the same history; the
   first page works before any click; each endpoint is tested and monitored on its own / two requests per click.
3. One endpoint that writes and returns recommendations (`POST /events`): one request per click / mixes writing and
   reading, a second endpoint is still needed for the first page, and every recorded event pays for a recommendation.

## Decision
Option 2, plus `GET /health` for Docker and the cloud machine.

## Why
It is the only option that keeps the project's real-time idea (the service knows the visitor from Redis, click by
click), it is the design engineers expect, and the second request costs little (a recommendation takes under 5 ms
in process).

## Consequences
- The store sends the visitor id with every request and keeps no history.
- How many events are kept per visitor and when a visitor's session ends are decided with Redis.
- Load testing (phase 9) can replay events through `POST /events` and measure `GET /recommendations` separately.
