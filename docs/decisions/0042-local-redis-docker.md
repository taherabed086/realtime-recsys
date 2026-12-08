# 0042: Run Redis locally with Docker Desktop; fakeredis in tests

- Status: accepted
- Date: 2026-12-08

## Problem
The event store (decision 0041) needs a Redis server during development. Redis is built for Linux and has no current
official Windows build; the development PC had neither Docker nor WSL. The cloud service will run on Linux in Docker.

## Options considered
1. Docker Desktop (WSL 2 backend), Redis with `docker run -p 6379:6379 redis`: Docker is needed anyway in this phase
   (step 5) and in phase 10, and the local Redis is the one used in the cloud / a heavy install (several GB),
   WSL 2 and a restart, virtualization must be on.
2. WSL 2 with Ubuntu and `apt install redis-server`: real Redis on Linux, lighter / the same restart, and Docker is
   still needed a few days later.
3. Memurai (a Redis-compatible Windows program): quick, no WSL / not Redis itself, a separate commercial product,
   and Docker is still needed later.

For automated tests, in every option: fakeredis (a Python stand-in for Redis in memory), so pytest and GitHub Actions
need no server.

## Decision
Option 1: Docker Desktop, per-user installation, WSL 2 backend, Linux containers only. Tests use fakeredis.

## Why
The phase needs Docker anyway, so the install cost is paid once, and development matches the cloud.

## Consequences
- `RedisEventStore` (`realtime_recsys/event_store.py`) is used when REDIS_URL is set; the in-memory store otherwise.
- Libraries: redis (runtime), fakeredis (development only).
- The real Redis is checked by hand once Docker Desktop runs; the tests do not need it.
