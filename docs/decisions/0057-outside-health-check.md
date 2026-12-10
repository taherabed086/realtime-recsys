# 0057: Outside health check from GitHub Actions

- Status: accepted
- Date: 2026-12-10

## Problem
Prometheus and Grafana run on the same server as the api (decision 0055): if the
server stops (reclaimed, crashed, rebooted with a service down), the monitoring
stops with it and nobody is told. A reboot already showed Redis staying down
while the api still answered (`"store": false`).

## Options considered
1. A scheduled GitHub Actions workflow: every 15 minutes it requests `/health`
   and fails unless the answer has `"store": true`; GitHub emails on a failed
   scheduled run. Free for a public repository, lives in git next to the code,
   no new account. Costs: GitHub's schedule is best effort (runs can start late),
   and scheduled workflows of a public repository are turned off after 60 days
   without activity in it.
2. An uptime service such as UptimeRobot: checks every few minutes from several
   places, made for this. Costs a new account, configuration outside git, and the
   free plan's limits.

## Decision
Option 1.

## Why
It uses tools we already have, the check is code we can read and review, and a
15-minute delay is enough for a demo.

## Consequences
- Three tries 20 s apart, so the restart during a deploy is not an alarm.
- Emails depend on the GitHub notification settings (Actions, failed workflows).
- If the repository stays quiet for 60 days, the schedule must be re-enabled in
  the Actions tab.
