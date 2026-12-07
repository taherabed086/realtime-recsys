"""Experiment tracking with a local MLflow (decision 0033).

Only experiment scripts import this module; serving does not need MLflow.
"""

import subprocess

import mlflow


def git_commit():
    """The current git commit, with "-dirty" when there are uncommitted changes."""
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    changes = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return f"{commit}-dirty" if changes else commit


def log_run(experiment, run_name, params, metrics):
    """Record one run: its settings (params), its results (metrics) and the code version."""
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=run_name):
        mlflow.set_tag("git_commit", git_commit())
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
