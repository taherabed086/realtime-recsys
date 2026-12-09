# 0047: Resources of the service during load tests: 1 CPU, 2 GB

- Status: accepted
- Date: 2026-12-09

## Problem
The development PC gives Docker 10 CPUs and about 8 GB; the cloud server (budget about $25) will be much smaller.
Without limits the numbers would be better than reality, and Locust, on the same machine (decision 0046), shares
the CPUs, so we could not tell whether slowness comes from the service or from the load generator.
The service is one Python process (one uvicorn worker): because of the GIL it uses about one CPU whatever it is
given; each extra worker loads the tables again (about 650 MB each).

## Options considered
1. 1 CPU, 2 GB (the smallest reasonable server): a guaranteed floor; if the service holds here it holds anywhere /
   a second worker cannot be tested usefully.
2. 2 CPU, 2 GB (a typical small server): closest to what we will probably rent, allows testing a second worker
   (two workers about 1.3 GB) / numbers a little better than reality if we end up with 1 CPU.
3. No limits: no change / numbers that match no server we will rent, and interference with Locust.

## Decision
Option 1: `cpus: 1`, `mem_limit: 2g` on the api service. Redis (about 21 MB) has no limit.

## Why
A floor that any rented server will meet or beat: the numbers we publish cannot be too optimistic.

## Consequences
- The number of workers is not studied here; with one CPU, one worker is the right setting.
- The numbers are measured again on the cloud machine in phase 10.
