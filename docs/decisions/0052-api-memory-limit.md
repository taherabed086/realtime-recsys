# 0052: Raise the api memory limit to 5 GB

- Status: accepted
- Date: 2026-12-10

## Problem
On the Oracle server the api was killed while loading the models
(`OOMKilled=true`, exit code 137) and restarted in a loop. The kernel log showed
about 2.09 GB in use when it hit the 2 GB limit of decision 0047.

Measured with the same image and no limit (`ru_maxrss`), loading the models
peaks at 3,749 MB on the server (arm64) and 3,279 MB on the laptop (x86).
Polars reads the whole neighbor table (34 million pairs, 782 MB as a frame) and
we convert it to compact numpy arrays, so for a moment both copies exist. With
the 5 GB limit, the container's cgroup `memory.peak` on the server is 3,693 MiB,
and the api then settles at about 620 MiB.

It worked locally only because Docker Desktop (WSL 2) has swap and `mem_limit`
allows the same amount of swap by default; the short peak went to disk. The
server has no swap. The steady memory of the load test (615-710 MB, decision
0048) is confirmed on the server; only the start-up peak was hidden.

## Options considered
1. Raise `mem_limit` to 5 GB: one line, the memory exists (12 GB, free), the limit
   still protects against leaks. Does not remove the waste of the peak.
2. Add a swap file on the server: same conditions as the laptop, but it hides the
   problem, and swap on network block storage is slow if used while serving.
3. Lower the peak in `artifacts.py` (read column by column, convert each to numpy,
   free the frame at once): the real fix, but code changes, re-checking identical
   tables, and an unknown gain until measured.

## Decision
Option 1: `mem_limit: 5g` for the api.

## Why
It solves the crash with one line and no risk, using memory we already have.
Swap is rejected because it hides the problem and slows serving.

## Consequences
- The api needs about 3.7 GB for a few seconds at start and about 620 MiB after.
- Option 3 stays the upgrade if memory is ever needed for something else
  (for example monitoring).
- Memory numbers measured under Docker Desktop must be read with swap in mind.
