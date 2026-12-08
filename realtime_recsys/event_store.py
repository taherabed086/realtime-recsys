"""Where the service keeps each visitor's recent events (decision 0041).

Rules: the last MAX_EVENTS events of a visitor; the list ends SESSION_SECONDS after the visitor's last event.
InMemoryEventStore is for tests and local runs; the Redis store follows the same rules and methods.
"""

import time

import redis
from redis.exceptions import RedisError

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


class RedisEventStore:
    """The visitor events in Redis: one list per visitor, oldest first (decisions 0040, 0041).

    add() runs RPUSH (append), LTRIM (keep the last max_events) and EXPIRE (end the session
    session_seconds after this event) in one transaction, so the three always happen together.
    """

    def __init__(self, client, max_events=MAX_EVENTS, session_seconds=SESSION_SECONDS):
        self.client = client
        self.max_events = max_events
        self.session_seconds = session_seconds

    @classmethod
    def from_url(cls, url, **kwargs):
        return cls(redis.Redis.from_url(url), **kwargs)

    @staticmethod
    def key(visitor_id):
        return f"visitor:{visitor_id}:events"

    def add(self, visitor_id, product_id, event_type):
        key = self.key(visitor_id)
        pipe = self.client.pipeline(transaction=True)
        pipe.rpush(key, product_id)
        pipe.ltrim(key, -self.max_events, -1)
        pipe.expire(key, self.session_seconds)
        pipe.execute()

    def recent(self, visitor_id):
        return [int(value) for value in self.client.lrange(self.key(visitor_id), 0, -1)]

    def ping(self):
        try:
            return bool(self.client.ping())
        except (RedisError, OSError):  # the service stays up and reports the store as down
            return False
