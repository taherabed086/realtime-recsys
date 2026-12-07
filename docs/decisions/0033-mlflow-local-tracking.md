# 0033: Track experiments with a local MLflow, default storage

- Status: accepted
- Date: 2026-12-07

## Problem
Until phase 6, results were printed in the terminal and copied by hand into CLAUDE.md and the decisions.
Phase 7 brings many experiments (ablations, business rules, error analysis, maybe tuning). Copying by hand
forgets settings (which features, which days, which commit), makes copy mistakes, and makes it hard to compare
many runs. CLAUDE.md already says all phase 7 experiments are tracked in MLflow; the open question was the setup.

## Options considered
1. Local MLflow with its default storage, outside git: simplest, no server, a UI to compare runs when needed,
   common in personal projects and small teams / runs live on the desktop only, not on the laptop.
2. MLflow with an explicit SQLite database: gives the Model Registry / extra setup; the registry is not needed
   (in phase 8 the API loads the model file directly).
3. No MLflow, a CSV of results in the repository: simplest, visible from any machine / against the project plan,
   no UI, and loses a tool often asked about in MLOps interviews.

## Decision
Option 1.
- MLflow is a development dependency (`uv add --dev mlflow`): it is for experiments on the desktop;
  the serving API does not need it.
- Its local files (`mlflow.db`, `mlruns/`, `mlartifacts/`) are in `.gitignore`.
- Each run logs: params (feature version, objective, table and case days, seed), metrics (Recall@10, NDCG@10,
  number of trees, training time) and the current git commit.
- The model itself is not logged in MLflow for now; saving it belongs to phase 8.

## Why
It is the simplest setup that does what we need: every run is recorded automatically with its settings and
its code version, and runs can be compared in a UI.

## Consequences
- Installed version: mlflow 3.18.0. The documentation page says the default storage is a local `mlruns` folder,
  but with no tracking URI set this version uses a local SQLite file, `mlflow.db`, in the project folder.
  It is still a local file with no server, so the decision does not change; the Model Registry is available if ever needed.
- The UI is started with `uv run mlflow server --port 5000` and opened at http://127.0.0.1:5000.
- Numbers that matter for decisions are still written in the decision records and CLAUDE.md;
  MLflow is the full log, the records are the summary.
