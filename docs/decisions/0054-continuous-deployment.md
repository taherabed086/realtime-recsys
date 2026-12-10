# 0054: Continuous deployment from GitHub Actions

- Status: accepted
- Date: 2026-12-10

## Problem
Every change reached the server by hand (ssh, `git pull`, rebuild). That is easy
to forget, and nothing stopped code whose tests failed from being deployed. We
want a tested change on main to reach the server by itself.

## Options considered
1. Push-based: after the checks pass on main, GitHub Actions connects to the
   server over ssh, updates the code, rebuilds, then checks the public
   `/health`. The usual setup for small and medium projects; deploys only tested
   code; success or failure is visible in GitHub. Costs an ssh key stored in
   GitHub Secrets.
2. Pull-based: a timer on the server checks GitHub every few minutes and updates
   (the idea behind tools like ArgoCD). No secret in GitHub, but it does not know
   whether the tests passed, it is delayed, and failures are only visible on
   the server.
3. A manual `deploy.sh`: simplest, but not CI/CD and depends on memory.

## Decision
Option 1, with a key used only for deployment.

## Why
It is what "CI/CD" means to a reader: test, deploy automatically, check health.
The weak point (a key in GitHub) is reduced:
- The deploy key is separate from the personal key, so it can be revoked alone.
- On the server it is a forced command with `restrict`: whatever the client
  asks, the key can only run `scripts/deploy.sh` (no shell, no forwarding).
- The server's host key is pinned in the workflow, so the runner cannot be sent
  to an impostor.

## Consequences
- `scripts/deploy.sh` resets the server copy to `origin/main`, runs
  `docker compose --profile public up -d --build` and removes dangling images.
- The api restarts on every deployment: a short downtime while the models load
  (about 12 s), acceptable for a demo.
- `models/` is still copied by hand after a re-export (decision 0051).
- If the instance is recreated, the IP and the host key in the workflow change.
- The secret `DEPLOY_SSH_KEY` holds the private key as one base64 line. Pasted as
  seven lines it arrived broken twice (a browser submits CRLF line ends, and a
  paste can be cut); one line cannot be changed that way. The workflow prints the
  key's public fingerprint so a wrong secret is visible at once.
- Bootstrap: the forced command runs `scripts/deploy.sh` from the server's copy,
  so a new server needs one manual `git pull` before the first automatic deploy.
