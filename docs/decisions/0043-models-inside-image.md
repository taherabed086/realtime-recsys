# 0043: The model files go inside the service image

- Status: accepted
- Date: 2026-12-08

## Problem
The service cannot start without `models/` (about 225 MB: neighbors, transitions, products, popular list, ranker).
A container only sees files that are put into it or connected to it, and these files are not in git (and must not be).
We had to choose how they reach the container, locally and later on the cloud machine (phase 10).

## Options considered
1. Copy them into the image (`COPY models/` in the Dockerfile): the image is one complete thing, code and model
   together; deploying is "pull the image and run it"; new code can never run with an old model by mistake; going back
   means running the previous image / the image is about 225 MB larger, and a new model needs a new image.
2. Mount them from the host (a volume): small image, a model update needs only new files and a restart / two things
   to copy and keep in step on the server; new code may run with old files unnoticed.
3. Download them at start from cloud storage (for example S3): what large companies do with a model registry /
   storage account, keys, slower start, some cost from a budget of about $25, for a single server.

## Decision
Option 1.

## Why
One server and a model that changes rarely: a complete image is the simplest to deploy and the hardest to get wrong
(an immutable artifact).

## Consequences
- The image must be built on a machine that has `models/` (the desktop PC, after `export_artifacts.py`).
- `.dockerignore` must keep `data/`, `.venv/` and other large or private files out of the build.
- The serving image must not carry training-only libraries (see the next decision).
