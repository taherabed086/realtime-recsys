"""Where the service keeps each visitor's recent events (decision 0041).

Rules: the last MAX_EVENTS events of a visitor; the list ends SESSION_SECONDS after the visitor's last event.
InMemoryEventStore is for tests and local runs; the Redis store follows the same rules and methods.
"""

import time

MAX_EVENTS = 50
SESSION_SECONDS = 30 * 60


class InMemoryEventStore:
    """add() and recent() like the Redis store, kept in a dict (one process only)."""

    def __init__(
        self, max_events=MAX_EVENTS, session_seconds=SESSION_SECONDS, clock=time.monotonic
    ):
        self.max_events = max_events
        self.session_seconds = session_seconds
        self.clock = clock  # replaceable in tests, to move time forward
        self._visitors = {}  # visitor id -> (time of the last event, list of product ids)

    def add(self, visitor_id, product_id, event_type):
        """Record one event. Every event type is kept (decision 0041)."""
        now = self.clock()
        items = self.recent(visitor_id)
        items = (items + [product_id])[-self.max_events :]
        self._visitors[visitor_id] = (now, items)

    def recent(self, visitor_id):
        """The visitor's products, oldest first; empty if the session ended or never started."""
        last_time, items = self._visitors.get(visitor_id, (None, []))
        if last_time is None or self.clock() - last_time > self.session_seconds:
            self._visitors.pop(visitor_id, None)
            return []
        return list(items)

    def ping(self):
        return True
