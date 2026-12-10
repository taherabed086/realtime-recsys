"""The recommendation API (decision 0040).

POST /events                       record what a visitor did
GET  /recommendations/{visitor_id} 10 products from the visitor's recent events
GET  /health                       the service is up and its store answers
GET  /metrics                      numbers for Prometheus (decision 0055; not public)

Run locally: uv run uvicorn realtime_recsys.api:app --port 8000
The events go to Redis when the environment variable REDIS_URL is set (for example
redis://localhost:6379/0), otherwise to an in-memory store (one process only).
"""

from contextlib import asynccontextmanager
import os
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from realtime_recsys.config import MODELS_DIR
from realtime_recsys.event_store import InMemoryEventStore, RedisEventStore
from realtime_recsys.monitoring import Metrics
from realtime_recsys.recommender import Recommender


class Event(BaseModel):
    visitor_id: str = Field(min_length=1, max_length=100)
    product_id: int
    event_type: Literal["view", "cart", "purchase"] = "view"


class Item(BaseModel):
    product_id: int
    score: float | None
    source: Literal["ranker", "popular"]


class Recommendations(BaseModel):
    visitor_id: str
    n_events: int
    items: list[Item]


def default_store():
    url = os.environ.get("REDIS_URL")
    return RedisEventStore.from_url(url) if url else InMemoryEventStore()


def create_app(recommender=None, store=None):
    """The app. Tests pass a small recommender and store; the real service loads models/ at start."""

    @asynccontextmanager
    async def lifespan(app):
        app.state.recommender = recommender or Recommender.from_directory(MODELS_DIR)
        app.state.store = store or default_store()
        yield

    app = FastAPI(title="realtime-recsys", lifespan=lifespan)
    metrics = Metrics()
    app.middleware("http")(metrics.middleware)

    @app.post("/events", status_code=204)
    def add_event(event: Event):
        app.state.store.add(event.visitor_id, event.product_id, event.event_type)
        metrics.events.labels(event.event_type).inc()

    @app.get("/recommendations/{visitor_id}", response_model=Recommendations)
    def recommendations(visitor_id: str, k: int = 10):
        k = max(1, min(k, 50))
        items = app.state.store.recent(visitor_id)
        recommended = app.state.recommender.recommend(items, k=k)
        for item in recommended:
            metrics.items.labels(item["source"]).inc()
        return {"visitor_id": visitor_id, "n_events": len(items), "items": recommended}

    @app.get("/health")
    def health():
        return {"status": "ok", "store": app.state.store.ping()}

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics():
        return metrics.response()

    return app


app = create_app()
