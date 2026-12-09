# 0046: Run Locust in a container on the service's Docker network

- Status: accepted
- Date: 2026-12-09

## Problem
The first load test (10 visitors, 20 s, Locust on Windows) gave POST /events p50 45 ms, slower than
GET /recommendations (7 ms), although writing one event to Redis should be far cheaper. We looked for the cause
before trusting any number (sequential requests on one keep-alive connection, p50):

| where the requests come from | POST /events | GET /recommendations |
|---|---|---|
| Windows, through Docker Desktop's port forwarding | 42.6 ms | 4.5 ms |
| another container on the same Docker network | 0.9 ms | 3.5 ms |
| inside the service container | 0.9 ms | 3.5 ms |

Further checks from Windows: only requests whose body the server reads are slow (POST /events with a good or a bad
body: 44 ms; POST /health, refused before reading the body: 1.2 ms). Turning on TCP_NODELAY in the client changed
nothing (and urllib3, used by Locust, already sets it). The extra time is added by the layer that forwards
connections from Windows into the WSL 2 machine; its size (about 40 ms) matches the known delayed-ACK / Nagle
interaction, but we did not prove where inside that layer it happens. The cloud server runs Linux without this layer.

## Options considered
1. Locust in a container on the same Docker network (official `locustio/locust` image, a `loadtest` service in
   docker-compose that runs only when asked): measures the service without the Windows layer, closest to the Linux
   server / Locust shares the machine's CPU with the service.
2. Locust on Windows: no change / adds about 42 ms to every POST that production will not have.
3. Locust on Windows against the service run directly on Windows (no Docker): avoids the layer / not what we deploy.

## Decision
Option 1, with `locustio/locust:2.48.0` (the same version as the development dependency).

## Why
It is the only option that measures what we deploy, without a distortion that has nothing to do with our code.

## Consequences
- Latency numbers from Windows through Docker Desktop must never be reported.
- The load generator and the service share the CPU; the next decision limits the service's resources.
- The numbers are measured again on the cloud machine in phase 10.
