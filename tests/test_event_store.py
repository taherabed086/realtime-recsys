from realtime_recsys.event_store import InMemoryEventStore


class Clock:
    """A clock the test moves by hand."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_events_come_back_oldest_first():
    store = InMemoryEventStore()
    for product in [101, 205, 101]:
        store.add("sara", product, "view")

    assert store.recent("sara") == [101, 205, 101]
    assert store.recent("omar") == []


def test_only_the_last_events_are_kept():
    store = InMemoryEventStore(max_events=3)
    for product in [1, 2, 3, 4, 5]:
        store.add("sara", product, "view")

    assert store.recent("sara") == [3, 4, 5]


def test_session_ends_after_inactivity_and_each_event_extends_it():
    clock = Clock()
    store = InMemoryEventStore(session_seconds=1800, clock=clock)

    store.add("sara", 1, "view")
    clock.now = 1700
    store.add("sara", 2, "cart")  # 28 minutes later: same session, timer starts again
    clock.now = 1700 + 1800
    assert store.recent("sara") == [1, 2]  # exactly 30 minutes after the last event: still open

    clock.now = 1700 + 1801
    assert store.recent("sara") == []  # more than 30 minutes: a new visit
    store.add("sara", 3, "view")
    assert store.recent("sara") == [3]
