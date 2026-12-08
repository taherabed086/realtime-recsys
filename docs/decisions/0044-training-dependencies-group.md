# 0044: Training-only libraries in a separate dependency group

- Status: accepted
- Date: 2026-12-08

## Problem
torch (cu130, 2,890 MB installed) and implicit (ALS) were runtime dependencies, so any `uv sync` in the service image
would install them. The service uses neither: torch was only a GPU check (decision 0021) and ALS was rejected (phase 5);
no file of the package imports them. The image would be about 3.5 GB instead of a few hundred MB: slower to build,
to push and to deploy, and more disk on a small server.

## Options considered
1. A `train` dependency group in `pyproject.toml` (a uv feature): locally uv installs `dev` and `train` by default;
   the image installs only the `[project]` dependencies from the same `uv.lock` / a small change in `pyproject.toml`.
2. A hand-written list in the Dockerfile (`pip install fastapi uvicorn lightgbm ...`): quick / two lists that drift
   apart, and versions in the image may differ from `uv.lock` (for example another LightGBM than the one we trained with).
3. Keep everything: no change / an image of about 3.5 GB, mostly an unused library.

## Decision
Option 1: `train = [implicit, torch]`, `[tool.uv] default-groups = ["dev", "train"]`.

## Why
One source of truth (`uv.lock`) and a small image; separating training and serving libraries is a basic MLOps practice.

## Consequences
- The image installs with `uv sync --frozen --no-default-groups` (not `--no-dev`: that would still add `train`).
  Checked with `uv export --no-default-groups`: no torch, implicit or nvidia packages.
- Local work does not change: plain `uv sync` installs everything, and all 98 tests pass.
- A new training-only library goes in with `uv add --group train`.
