"""Load test: simulated visitors replay real test-day sessions (decision 0045).

Each simulated visitor takes a real session and a fresh visitor id, asks for the first page, then for every event
sends POST /events and GET /recommendations, waiting 1-3 seconds between clicks. When its session ends it starts a
new one with a new id.

Needs data/processed/replay_sessions.json (uv run python -m realtime_recsys.build_replay) and a running service.
Run it inside Docker, not from Windows (decision 0046), for example 50 visitors for 2 minutes:
  docker compose --profile loadtest run --rm loadtest -u 50 -r 10 -t 2m
"""

import json
import os
from pathlib import Path
import random
import uuid

from locust import HttpUser, between, task

# In the loadtest container (decision 0046) the file is mounted elsewhere and REPLAY_PATH says where.
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "replay_sessions.json"
REPLAY_PATH = Path(os.environ.get("REPLAY_PATH", DEFAULT_PATH))
SESSIONS = json.loads(REPLAY_PATH.read_text())


class Visitor(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.start_session()

    def start_session(self):
        self.visitor_id = f"load-{uuid.uuid4().hex}"
        self.events = random.choice(SESSIONS)
        self.position = 0
        self.recommend()  # the first page, before any click

    def recommend(self):
        with self.client.get(
            f"/recommendations/{self.visitor_id}",
            name="GET /recommendations",
            catch_response=True,
        ) as response:
            if response.status_code != 200 or len(response.json().get("items", [])) != 10:
                response.failure(f"bad answer: {response.status_code}")

    @task
    def click(self):
        if self.position >= len(self.events):
            self.start_session()
            return
        product_id, event_type = self.events[self.position]
        self.position += 1
        self.client.post(
            "/events",
            json={"visitor_id": self.visitor_id, "product_id": product_id, "event_type": event_type},
            name="POST /events",
        )
        self.recommend()
