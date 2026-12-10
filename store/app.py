"""Demo store (decisions 0058-0060): a visitor clicks products, the recommendations follow.

The store is a client of the api: it sends POST /events and reads
GET /recommendations/{visitor_id}; it never touches Redis or the models. Product
details come from its own catalog (hydration, decision 0059).

Run locally (with the api on port 8000):
    uv run streamlit run store/app.py
Environment: API_URL (default http://localhost:8000), CATALOG_PATH (default
data/store/catalog.parquet).
"""

import os
import uuid

import httpx
import pandas as pd
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")
CATALOG_PATH = os.environ.get("CATALOG_PATH", "data/store/catalog.parquet")
N_BROWSE = 12
N_RECOMMENDED = 10


@st.cache_data
def load_catalog():
    catalog = pd.read_parquet(CATALOG_PATH).set_index("product_id")
    known = catalog.dropna(subset=["category_code"])
    # Categories by popularity, most popular first (decision 0060).
    categories = known.groupby("category_code")["n_events"].sum().sort_values(ascending=False)
    return catalog, known, list(categories.index)


@st.cache_resource
def api_client():
    return httpx.Client(base_url=API_URL, timeout=5.0)


def new_visitor():
    st.session_state.visitor_id = f"store-{uuid.uuid4().hex[:8]}"


def send_event(product_id: int, event_type: str):
    try:
        api_client().post(
            "/events",
            json={
                "visitor_id": st.session_state.visitor_id,
                "product_id": product_id,
                "event_type": event_type,
            },
        ).raise_for_status()
    except httpx.HTTPError as error:
        st.session_state.error = f"Could not record the click: {error}"


def recommendations() -> list[int]:
    response = api_client().get(
        f"/recommendations/{st.session_state.visitor_id}", params={"k": N_RECOMMENDED}
    )
    response.raise_for_status()
    return [item["product_id"] for item in response.json()["items"]]


def text(value) -> str:
    return "unknown" if pd.isna(value) else str(value)


def product_card(catalog, product_id: int, key: str):
    """Brand, category and price, with View and Add to cart buttons."""
    row = catalog.loc[product_id] if product_id in catalog.index else None
    with st.container(border=True):
        if row is None:
            st.markdown(":gray[unknown product]")
        else:
            brand = text(row["brand"])
            st.markdown(f"**{brand}**" if brand != "unknown" else ":gray[unknown brand]")
            category = text(row["category_code"]).replace(".", " › ")
            st.caption(category)
            st.markdown(f"${row['price']:,.2f}")
        left, right = st.columns(2)
        left.button(
            "View",
            key=f"{key}-view-{product_id}",
            on_click=send_event,
            args=(product_id, "view"),
            use_container_width=True,
        )
        right.button(
            "Add to cart",
            key=f"{key}-cart-{product_id}",
            on_click=send_event,
            args=(product_id, "cart"),
            use_container_width=True,
        )


def main():
    st.set_page_config(page_title="realtime-recsys demo store", layout="wide")
    if "visitor_id" not in st.session_state:
        new_visitor()
    catalog, known, categories = load_catalog()

    title, visitor = st.columns([4, 1])
    title.title("realtime-recsys demo store")
    title.caption(
        "Click products: the recommendations on the right are computed from your clicks, "
        "at the moment you click."
    )
    visitor.caption(f"visitor: `{st.session_state.visitor_id}`")
    visitor.button("New visitor", on_click=new_visitor, use_container_width=True)

    if error := st.session_state.pop("error", None):
        st.error(error)

    browse, recommended = st.columns([3, 2], gap="large")

    with browse:
        st.subheader("Browse")
        category = st.selectbox(
            "Category", categories, format_func=lambda code: code.replace(".", " › ")
        )
        products = (
            known[known["category_code"] == category]
            .sort_values("n_events", ascending=False)
            .head(N_BROWSE)
            .index
        )
        columns = st.columns(3)
        for i, product_id in enumerate(products):
            with columns[i % 3]:
                product_card(catalog, product_id, "browse")

    with recommended:
        st.subheader("Recommended for you")
        try:
            items = recommendations()
        except httpx.HTTPError as error:
            st.error(f"The recommendation service did not answer: {error}")
            items = []
        for product_id in items:
            product_card(catalog, product_id, "rec")


main()
