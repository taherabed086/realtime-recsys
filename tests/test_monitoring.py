from tests.test_api import client


def metric_lines(api):
    response = api.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    return [line for line in response.text.splitlines() if not line.startswith("#")]


def test_requests_are_counted_by_route_template():
    with client() as api:
        api.post("/events", json={"visitor_id": "sara", "product_id": 1})
        api.get("/recommendations/sara", params={"k": 4})
        api.get("/recommendations/omar", params={"k": 4})
        lines = metric_lines(api)

    route = 'route="/recommendations/{visitor_id}"'
    assert f'http_requests_total{{method="GET",{route},status="200"}} 2.0' in lines
    assert 'http_requests_total{method="POST",route="/events",status="204"} 1.0' in lines
    # one label value per route, not per visitor
    assert not any("sara" in line or "omar" in line for line in lines)
    assert f'http_request_duration_seconds_count{{method="GET",{route}}} 2.0' in lines


def test_errors_and_unknown_paths_are_counted():
    with client() as api:
        api.post("/events", json={"visitor_id": "sara", "product_id": 1, "event_type": "like"})
        api.get("/no/such/page")
        lines = metric_lines(api)

    assert 'http_requests_total{method="POST",route="/events",status="422"} 1.0' in lines
    assert 'http_requests_total{method="GET",route="unmatched",status="404"} 1.0' in lines


def test_events_and_item_sources_are_counted():
    with client() as api:
        for product in [1, 2, 3]:
            api.post("/events", json={"visitor_id": "sara", "product_id": product, "event_type": "view"})
        api.get("/recommendations/sara", params={"k": 4})  # 3 ranked + 1 popular (test_api)
        lines = metric_lines(api)

    assert 'visitor_events_total{event_type="view"} 3.0' in lines
    assert 'recommended_items_total{source="ranker"} 3.0' in lines
    assert 'recommended_items_total{source="popular"} 1.0' in lines


def test_metrics_requests_are_not_counted():
    with client() as api:
        metric_lines(api)
        lines = metric_lines(api)

    assert not any('route="/metrics"' in line for line in lines)
