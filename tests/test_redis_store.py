import fakeredis
from fastapi.testclient import TestClient

from realtime_recsys.api import create_app
from realtime_recsys.event_store import RedisEventStore
from realtime_recsys.recommender import Recommender
from tests.test_recommender import NEIGHBORS, POPULAR, ScoreIsFirstFeature


def store(**kwargs):
    return RedisEventStore(fakeredis.FakeRedis(), **kwargs)


def test_events_come_back_oldest_first_per_visitor():
    s = store()
    for product in [101, 205, 101]:
        s.add("sara", product, "view")

    assert s.recent("sara") == [101, 205, 101]
    assert s.recent("omar") == []


def test_only_the_last_events_are_kept():
    s = store(max_events=3)
    for product in [1, 2, 3, 4, 5]:
        s.add("sara", product, "view")

    assert s.recent("sara") == [3, 4, 5]


def test_every_event_sets_the_session_timer():
    s = store(session_seconds=1800)
    s.add("sara", 1, "view")

    assert s.client.ttl(s.key("sara")) == 1800


def test_ping_reports_a_down_store_without_failing():
    class Down:
        def ping(self):
            raise ConnectionError("no redis")

    assert store().ping() is True
    assert RedisEventStore(Down()).ping() is False


def test_api_works_with_the_redis_store():
    recommender = Recommender(ScoreIsFirstFeature(), NEIGHBORS, {}, {}, POPULAR, ["cf_last"])
    with TestClient(create_app(recommender, store())) as api:
        for product in [1, 2, 3]:
            api.post("/events", json={"visitor_id": "sara", "product_id": product})
        response = api.get("/recommendations/sara", params={"k": 4})

    assert [item["product_id"] for item in response.json()["items"]] == [10, 12, 11, 50]
