"""Build the session file the load test replays (decision 0045).

Sessions are sampled uniformly from ALL test-day sessions (single-event visits included, as in real traffic).
Each keeps its events in time order (product id and event type), at most MAX_EVENTS (decision 0041).
Output: data/processed/replay_sessions.json, a list of sessions; a session is a list of [product_id, event_type].

Run: uv run python -m realtime_recsys.build_replay
"""

import json

import polars as pl

from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.event_store import MAX_EVENTS
from realtime_recsys.split import split_by_day

REPLAY_PATH = PROCESSED_DATA_DIR / "replay_sessions.json"
N_SESSIONS = 20_000
SEED = 42


def replay_sessions(events, n_sessions=N_SESSIONS, seed=SEED, max_events=MAX_EVENTS):
    """A sample of sessions: list of lists of (product_id, event_type), oldest first."""
    sessions = (
        events.drop_nulls("user_session")
        .with_row_index("row")
        .sort(["user_session", "event_time", "row"])
        .group_by("user_session", maintain_order=True)
        .agg(pl.col("product_id").head(max_events), pl.col("event_type").head(max_events))
    )
    sample = sessions.sample(min(n_sessions, sessions.height), seed=seed).sort("user_session")
    return [
        [[int(p), str(t)] for p, t in zip(products, types)]
        for products, types in sample.select("product_id", "event_type").iter_rows()
    ]


def main():
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "user_session", "event_type", "product_id"],
    )
    _, _, test = split_by_day(events)
    sessions = replay_sessions(test)
    REPLAY_PATH.write_text(json.dumps(sessions))
    lengths = sorted(len(s) for s in sessions)
    print(
        f"saved {len(sessions):,} test-day sessions to {REPLAY_PATH}; events per session: "
        f"median {lengths[len(lengths) // 2]}, max {lengths[-1]}, total {sum(lengths):,}"
    )


if __name__ == "__main__":
    main()
