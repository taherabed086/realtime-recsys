# 0051: Build the image on the server

- Status: accepted
- Date: 2026-12-10

## Problem
The server (decision 0050) has an Arm (aarch64) CPU, so it needs an image built
for linux/arm64. The image holds the code and `models/` (about 225 MB), and
`models/` is not in git (decision 0043). We must choose where the image is built
and how it reaches the server. The choice also shapes the CI/CD that follows.

## Options considered
1. Build on the server: `git clone` the code, copy `models/` once with `scp`,
   run `docker compose up --build` there. Simplest, native Arm build, no extra
   account; CI/CD can later ssh in, `git pull` and rebuild. Costs a minute or two
   of server CPU per build; models are copied by hand when they change (rare).
2. Build locally with `docker buildx` for arm64 and push to a registry (for
   example GitHub Container Registry); the server pulls. The most common pattern
   in companies (the same image moves between environments). Costs slow QEMU
   emulation on our x86 machine, a registry account and token, and the image
   carries the models (public image, or private storage limits).
3. Build locally, then `docker save | ssh ... docker load`. No registry, but the
   same slow emulation and the whole image is sent on every update.

## Decision
Option 1: build on the server.

## Why
It is the simplest, the build is native (no emulation), it costs nothing, and it
gives a clear CI/CD path (push to main, then GitHub Actions updates the server).

## Consequences
- `models/` lives on the server and is copied with `scp` after every re-export.
- The image is built from whatever commit is checked out on the server.
- A registry (option 2) is the natural upgrade if we ever need the exact same
  image in several places or want rollbacks by image tag.
