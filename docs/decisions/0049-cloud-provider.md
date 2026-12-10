# 0049: Cloud server: Oracle Cloud Always Free (Arm)

- Status: accepted
- Date: 2026-12-10

## Problem
The service needs a Linux server that is always on and runs `docker compose` (api + Redis). Needs from our
measurements: at least 2 GB of memory (the api uses 615-710 MB, plus Redis, the OS and Docker); 1 CPU gives a
capacity of about 227 requests/s (decision 0048), far more than the demo needs. The student has no money to spend.

## Options considered
Prices checked on 2026-12-10, mostly from third-party pages that do not fully agree; official pages must be checked.
1. Hetzner CX22/CX23 (2 vCPU, 4 GB, x86): about €4-4.50 a month before VAT, the cheapest paid option /
   still a monthly cost.
2. DigitalOcean (1 vCPU, 2 GB): $12 a month; the $200 student credit ended in August 2026 / a monthly cost.
3. Oracle Cloud Always Free, Arm (Ampere A1): free, up to 2 OCPUs and 12 GB according to most recent sources
   (cut from 4 OCPUs / 24 GB in 2026) / Arm, so the image must be built for linux/arm64; sources disagree on the
   limits and their dates; Oracle reclaims idle Always Free instances; free Arm capacity is often unavailable.
4. Azure for Students ($100 credit, no card, for eligible students): free for a while / the credit ends; VM prices
   not checked.

## Decision
Option 3: one Always Free Ampere A1 instance.

## Why
It is the only option without a cost, and its resources (2 OCPUs, 12 GB) are well above what the service needs.

## Consequences
- The image is built for linux/arm64 (`docker buildx`). Every library has a Linux aarch64 wheel in `uv.lock`
  (lightgbm, numpy, scipy, polars-runtime-32, pydantic-core), so nothing is compiled from source.
- The latency and capacity numbers of phase 9 were measured on x86 (the PC); they are measured again on the server.
- Idle reclamation, the account's limits and the instance's availability must be watched; if the instance cannot
  be created or keeps being reclaimed, Azure for Students (option 4) is the fallback.
- Creating the account needs the student's own details (and, as far as we know, a card for identity checks).
