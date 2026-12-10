# 0056: Reduce the server's memory to 6 GB (idle reclamation)

- Status: accepted
- Date: 2026-12-10

## Problem
Oracle's Always Free page: "Idle Always Free compute instances may be reclaimed
by Oracle", idle meaning that during 7 days all of these hold: CPU 95th
percentile under 20%, network under 20%, memory under 20% (A1 shapes only).
Measured on our server: CPU and network near zero outside tests, memory 13.7%
(1.6 GB used of 11.9 GB, total minus available). So the server qualifies as idle.
The page does not say whether reclaiming means stopping or deleting, nor whether
Pay As You Go accounts are exempt.

## Options considered
1. Reduce memory to 6 GB (2 OCPU / 6 GB): the real use (about 1.6 GB) becomes
   about 27%, above 20%, so the memory condition is false. It is right-sizing:
   we give back memory we do not use, which is what the policy wants. Costs one
   reboot and less headroom (the 3.7 GB model-loading peak still fits; two api
   workers would be tight); 27% is not a large margin, and we do not know exactly
   how Oracle's agent measures memory.
2. Accept the risk with a recovery plan (outside health check, everything in git):
   no change now, but the demo is down until rebuilt by hand (new IP, DuckDNS,
   workflow host key), possibly while someone opens the link.
3. Artificial load (a periodic job keeping the CPU above 20%): works by the rules
   but wastes shared resources on purpose and goes against the policy's intent.

Upgrading to Pay As You Go was not considered: the exemption is not stated on the
official page, and the card would be exposed to charges after any mistake.

## Decision
Option 1, plus an outside health check (option 2's safety net).

## Why
Usage then reflects reality: the server is not idle while we use it. The outside
check is needed anyway, because it detects any outage, whatever the cause.

## Consequences
- VM.Standard.A1.Flex 2 OCPU / 6 GB, within the free 2 OCPU / 12 GB.
- Memory use must be watched (Grafana) if services are added: the api peak
  (3.7 GB) plus the rest must stay under 6 GB.
- If memory use falls below 20% of 6 GB (1.2 GB), the server is idle again.
