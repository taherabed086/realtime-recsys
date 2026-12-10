"""The product catalog the demo store shows (decision 0059).

The api returns product ids only; the store adds the details from this table
(hydration), as a separate catalog would in a real shop.

Run: uv run python -m realtime_recsys.catalog
Writes data/store/catalog.parquet from days 1-24, the days of the serving tables.
"""

import polars as pl

from realtime_recsys.config import PROCESSED_DATA_DIR
from realtime_recsys.split import split_by_day

CATALOG_PATH = PROCESSED_DATA_DIR.parent / "store" / "catalog.parquet"


def most_frequent(events: pl.DataFrame, column: str) -> pl.DataFrame:
    """Per product, the most frequent non-null value of column (ties: smallest value)."""
    return (
        events.drop_nulls(column)
        .group_by("product_id", column)
        .len()
        .sort(["product_id", "len", column], descending=[False, True, False])
        .unique("product_id", keep="first", maintain_order=True)
        .select("product_id", column)
    )


def build_catalog(events: pl.DataFrame) -> pl.DataFrame:
    """One row per product: product_id, category_code, brand (null when never known), price (median),
    n_events (all its events, so the store can show the most popular products of a category first)."""
    per_product = events.group_by("product_id").agg(
        pl.col("price").median(), pl.len().cast(pl.Int64).alias("n_events")
    )
    return (
        per_product.join(most_frequent(events, "category_code"), on="product_id", how="left")
        .join(most_frequent(events, "brand"), on="product_id", how="left")
        .select("product_id", "category_code", "brand", "price", "n_events")
        .sort("product_id")
    )


def main():
    events = pl.read_parquet(
        PROCESSED_DATA_DIR / "events_clean.parquet",
        columns=["event_time", "product_id", "price", "category_code", "brand"],
    )
    train, val, _ = split_by_day(events)
    catalog = build_catalog(pl.concat([train, val]))
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    catalog.write_parquet(CATALOG_PATH)
    known = catalog.select(
        pl.col("category_code").is_not_null().mean().alias("with category"),
        pl.col("brand").is_not_null().mean().alias("with brand"),
    )
    print(f"{catalog.height:,} products -> {CATALOG_PATH}")
    print(known)


if __name__ == "__main__":
    main()
