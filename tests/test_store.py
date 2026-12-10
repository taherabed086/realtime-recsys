"""The demo store, run headless with Streamlit's AppTest against the real api code
(a small recommender and an in-memory store, as in test_api)."""

from pathlib import Path

import httpx
import polars as pl
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.test_api import client as api_client

STORE = Path(__file__).parents[1] / "store" / "app.py"


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    path = tmp_path / "catalog.parquet"
    pl.DataFrame(
        {
            "product_id": [1, 2, 3, 10, 11, 12, 50, 51, 52],
            "category_code": ["phone"] * 6 + ["tv"] * 3,
            "brand": ["acme", "acme", None, "beta", "beta", "acme", "gamma", "gamma", "gamma"],
            "price": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0],
            # phones are more popular than tvs, so phones are the first category
            "n_events": [90, 80, 70, 60, 50, 40, 9, 8, 7],
        }
    ).write_parquet(path)
    monkeypatch.setenv("CATALOG_PATH", str(path))
    st.cache_data.clear()
    st.cache_resource.clear()


def use_api(monkeypatch, client):
    """The store creates httpx.Client(base_url=..., timeout=...); give it this client instead."""
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client)


def run_store():
    at = AppTest.from_file(str(STORE), default_timeout=30).run()
    assert not at.exception
    return at


def shown(at, prefix):
    return [int(b.key.rsplit("-", 1)[1]) for b in at.button if b.key and b.key.startswith(prefix)]


def test_browse_shows_the_most_popular_products_of_the_first_category(catalog, monkeypatch):
    with api_client() as client:
        use_api(monkeypatch, client)
        at = run_store()

    assert at.selectbox[0].value == "phone"
    # a 3-column grid, filled row by row (1 2 3 / 10 11 12); AppTest reads it column by column
    assert shown(at, "browse-view-") == [1, 10, 2, 11, 3, 12]
    # a new visitor gets the popular list (decision 0039)
    assert shown(at, "rec-view-") == [11, 1, 50, 51, 52]
    assert any("unknown brand" in m.value for m in at.markdown)


def test_recommendations_follow_a_click(catalog, monkeypatch):
    with api_client() as client:
        use_api(monkeypatch, client)
        at = run_store()
        at.button(key="browse-view-1").click().run()
        after_view = shown(at, "rec-view-")
        visitor = at.session_state.visitor_id
        n_events = client.get(f"/recommendations/{visitor}").json()["n_events"]

    # same order as test_api for the input [1]: neighbors 11 and 10, then popular fill
    assert after_view == [11, 10, 50, 51, 52]
    assert n_events == 1


def test_new_visitor_starts_again(catalog, monkeypatch):
    with api_client() as client:
        use_api(monkeypatch, client)
        at = run_store()
        first = at.session_state.visitor_id
        at.button(key="browse-view-1").click().run()
        next(b for b in at.button if b.label == "New visitor").click().run()

    assert at.session_state.visitor_id != first
    assert shown(at, "rec-view-") == [11, 1, 50, 51, 52]


def test_the_store_says_so_when_the_api_fails(catalog, monkeypatch):
    broken = httpx.Client(
        base_url="http://api", transport=httpx.MockTransport(lambda request: httpx.Response(500))
    )
    use_api(monkeypatch, broken)
    at = run_store()

    assert shown(at, "rec-view-") == []
    assert any("did not answer" in e.value for e in at.error)
