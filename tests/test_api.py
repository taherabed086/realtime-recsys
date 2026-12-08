from fastapi.testclient import TestClient

from realtime_recsys.api import create_app
from realtime_recsys.event_store import InMemoryEventStore
from realtime_recsys.recommender import Recommender
from tests.test_recommender import NEIGHBORS, POPULAR, ScoreIsFirstFeature


def client():
    recommender = Recommender(ScoreIsFirstFeature(), NEIGHBORS, {}, {}, POPULAR, ["cf_last"])
    return TestClient(create_app(recommender, InMemoryEventStore()))


def ids(response):
    return [item["product_id"] for item in response.json()["items"]]


def test_first_page_of_a_new_visitor_is_popular():
    with client() as api:
        response = api.get("/recommendations/sara", params={"k": 3})

    assert response.status_code == 200
    assert response.json()["n_events"] == 0
    assert ids(response) == [11, 1, 50]
    assert {item["source"] for item in response.json()["items"]} == {"popular"}


def test_recommendations_follow_the_recorded_events():
    with client() as api:
        for product in [1, 2, 3]:
            assert api.post("/events", json={"visitor_id": "sara", "product_id": product}).status_code == 204
        response = api.get("/recommendations/sara", params={"k": 4})
        other = api.get("/recommendations/omar", params={"k": 4})

    # same order as the Recommender test: 10, 12, 11 ranked, then popular 50
    assert response.json()["n_events"] == 3
    assert ids(response) == [10, 12, 11, 50]
    assert other.json()["n_events"] == 0  # visitors do not see each other's events


def test_bad_events_are_refused():
    with client() as api:
        wrong_type = api.post(
            "/events", json={"visitor_id": "sara", "product_id": 1, "event_type": "like"}
        )
        no_product = api.post("/events", json={"visitor_id": "sara"})

    assert wrong_type.status_code == 422
    assert no_product.status_code == 422


def test_health():
    with client() as api:
        response = api.get("/health")

    assert response.json() == {"status": "ok", "store": True}
