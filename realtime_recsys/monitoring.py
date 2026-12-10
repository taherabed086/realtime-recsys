"""Service metrics for Prometheus (decision 0055).

Each app gets its own registry, so tests can create many apps without clashing.
Requests are labelled by route template (/recommendations/{visitor_id}), never by
the raw path: one label value per visitor would grow without limit.
"""

import time

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    ProcessCollector,
    generate_latest,
)
from starlette.requests import Request
from starlette.responses import Response

# Seconds. Fine steps below 100 ms, where the service lives (decision 0048).
LATENCY_BUCKETS = (0.0025, 0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 1.0, 2.5)


class Metrics:
    def __init__(self):
        self.registry = CollectorRegistry()
        # Memory and CPU of this process (process_resident_memory_bytes, ...); Linux only.
        ProcessCollector(registry=self.registry)
        self.requests = Counter(
            "http_requests",
            "HTTP requests by method, route template and status code.",
            ["method", "route", "status"],
            registry=self.registry,
        )
        self.latency = Histogram(
            "http_request_duration_seconds",
            "Time to answer an HTTP request.",
            ["method", "route"],
            buckets=LATENCY_BUCKETS,
            registry=self.registry,
        )
        self.events = Counter(
            "visitor_events",
            "Visitor events received, by type.",
            ["event_type"],
            registry=self.registry,
        )
        self.items = Counter(
            "recommended_items",
            "Recommended items, by source (ranker or popular fill, decision 0039).",
            ["source"],
            registry=self.registry,
        )

    async def middleware(self, request: Request, call_next):
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = request.scope.get("route")
            name = route.path if route is not None else "unmatched"
            if name != "/metrics":
                self.latency.labels(request.method, name).observe(time.perf_counter() - start)
                self.requests.labels(request.method, name, str(status)).inc()

    def response(self) -> Response:
        return Response(generate_latest(self.registry), media_type=CONTENT_TYPE_LATEST)
