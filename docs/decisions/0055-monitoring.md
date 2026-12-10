# 0055: Monitoring with Prometheus and Grafana

- Status: accepted
- Date: 2026-12-10

## Problem
The api is public, but we cannot see what happens in it: how many requests
arrive, the real latency (p50, p99), the errors (5xx), memory and CPU. Without
this we learn about a failure only when someone complains. No production service
runs without monitoring.

## Options considered
1. Prometheus + Grafana on the same server (two more containers in
   `docker-compose.yml`): the industry standard, free, under our control;
   Prometheus collects numbers every few seconds, Grafana draws them. Costs about
   300-500 MB of memory (11 GB are free) and config files; if the whole server
   dies, monitoring dies with it.
2. Grafana Cloud free tier with a small agent on the server: nothing to run
   ourselves, reachable anywhere, survives a server failure. Costs an account and
   token, an outside dependency, and free-tier limits we would have to check.
3. Structured logs and a script computing p50/p99 on demand: least effort, but no
   chart and no live view; it is not the dashboard phase 10 asks for.

## Decision
Option 1. The api exposes `/metrics` with the official Python client
(`prometheus-client`); Prometheus scrapes it inside the Docker network; Grafana
shows the dashboard.

## Why
It is the usual answer to "how do you monitor your service?", it is free, and
everything lives in `docker-compose.yml`, so it also runs on the laptop.
The official client is used directly (not a FastAPI plugin): one small
middleware, one fewer dependency, and full control of the labels.

## Consequences
- Metrics are labelled by route template (`/recommendations/{visitor_id}`), never
  by the raw path: one label value per visitor would grow without limit.
- `/metrics` is not public: Caddy answers 404 for it; Prometheus reads it from
  `api:8000` directly.
- Access to Grafana: an ssh tunnel only (port 3000 published on 127.0.0.1), the
  same key we already trust; nothing new faces the internet. Options weighed: a
  public login page behind Caddy (exposed to password guessing, needs constant
  updates) and a public read-only dashboard (impressive for a demo, but the same
  risks plus public numbers). Screenshots go in the README instead.
- The dashboard is a JSON file provisioned from git (dashboards as code), so a new
  server gets it without clicking.
- Monitoring on the same server cannot report the server's own death; an outside
  check of `/health` (for example a scheduled GitHub Actions job) covers that.
