# 0050: Server size and operating system

- Status: accepted
- Date: 2026-12-10

> Correction (2026-12-10): the official Always Free page gives "the first 1,500
> OCPU hours and 9,000 GB hours per month", equivalent to 2 OCPUs and 12 GB, not
> 4 and 24 as written below from memory. 2 OCPU / 12 GB was the whole free quota,
> not half. Memory was later reduced to 6 GB (decision 0056).

## Problem
Oracle Cloud Always Free gives up to 4 Ampere A1 OCPUs (1 OCPU = 1 Arm core) and
24 GB of memory, split as we like (wrong, see the correction above). We need one server for the api, Redis and,
later, monitoring. Too small and the services fight for the CPU, so the numbers
measured on the server cannot be compared with the load test (decision 0047: the
api had 1 CPU). We also need an operating system to install Docker on.

## Options considered
Size:
1. 1 OCPU / 6 GB: easiest to get, but the api, Redis, the system and monitoring
   share one core, so capacity falls below the measured 227 requests/s.
2. 2 OCPU / 12 GB: one full core for the api, as in the load test, and one for
   everything else; half of the free quota stays unused.
3. 4 OCPU / 24 GB: most power, but takes the whole quota, is harder to get, and
   we do not need it.

Operating system:
1. Ubuntu 24.04 (aarch64): the most common server system, most guides, Docker
   supports it officially.
2. Oracle Linux 9: Oracle's default, fewer guides, stricter SELinux and firewall
   defaults, Docker setup a little harder.

## Decision
VM.Standard.A1.Flex with 2 OCPU / 12 GB, running Ubuntu 24.04 (aarch64).

## Why
2 OCPU keeps the load-test conditions (one full core for the api), so the server
numbers can be compared with phase 9. Ubuntu is the simplest choice and what we
learn on it transfers to any other cloud.

## Consequences
- The image must be built for linux/arm64.
- Creation can fail with "Out of capacity"; then retry later or try a smaller shape.
- Oracle can reclaim idle Always Free instances; to be checked against the
  current official rules before the deployment is considered done.
