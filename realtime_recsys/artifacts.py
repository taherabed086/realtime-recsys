"""What serving loads: the ranker model and the tables, saved as files (decision 0038).

The neighbor and transition tables are kept as compact numpy arrays (about 12 bytes per pair instead of
about 100 in a dict). They answer exactly like the dicts used in training, so features_for_visitor
runs unchanged on them: no training-serving skew.
"""

import json

import lightgbm as lgb
import numpy as np
import polars as pl

from realtime_recsys.ranker_features import product_dict

MODEL_FILE = "ranker.txt"
NEIGHBORS_FILE = "neighbors.parquet"
TRANSITIONS_FILE = "transitions.parquet"
PRODUCTS_FILE = "products.parquet"
POPULAR_FILE = "popular.parquet"
METADATA_FILE = "metadata.json"


class _PairTable:
    """Rows (product_id, other_id, score) grouped by product_id, in arrays.

    The order of the other products inside a group is kept (best first), as in the dicts.
    Scores stay float64, as in training, so sums and ties give the same order.
    """

    def __init__(self, frame):
        frame = frame.select("product_id", "other_id", "score").with_row_index("row")
        # Group by product while keeping the given order inside each group.
        frame = frame.sort(["product_id", "row"])
        ids = frame["product_id"].to_numpy()
        self._keys, starts = np.unique(ids, return_index=True)
        self._offsets = np.append(starts, len(ids)).astype(np.int64)
        others = frame["other_id"].to_numpy()
        if len(others) and others.max() < 2**31 and others.min() >= -(2**31):
            others = others.astype(np.int32)  # product ids fit in 4 bytes
        self._others = others
        self._scores = frame["score"].to_numpy().astype(np.float64)

    def _slice(self, product):
        i = np.searchsorted(self._keys, product)
        if i == len(self._keys) or self._keys[i] != product:
            return None
        start, end = self._offsets[i], self._offsets[i + 1]
        return zip(self._others[start:end].tolist(), self._scores[start:end].tolist())

    def __contains__(self, product):
        return self._slice(product) is not None

    def __len__(self):
        return len(self._keys)


class NeighborTable(_PairTable):
    """Like the dict of to_neighbors: product -> list of (other, score), best first."""

    def get(self, product, default=None):
        pairs = self._slice(product)
        return default if pairs is None else list(pairs)


class TransitionTable(_PairTable):
    """Like the dict of transition_table: product -> dict(next product -> probability)."""

    def get(self, product, default=None):
        pairs = self._slice(product)
        return default if pairs is None else dict(pairs)

    def __getitem__(self, product):
        pairs = self._slice(product)
        if pairs is None:
            raise KeyError(product)
        return dict(pairs)


def save_artifacts(directory, model, neighbors, transitions, products, popular, metadata):
    """Write the model, the three tables (frames), the popular list and the metadata to `directory`."""
    directory.mkdir(parents=True, exist_ok=True)
    model.save_model(directory / MODEL_FILE)
    neighbors.write_parquet(directory / NEIGHBORS_FILE)
    transitions.write_parquet(directory / TRANSITIONS_FILE)
    products.write_parquet(directory / PRODUCTS_FILE)
    pl.DataFrame({"product_id": popular}).write_parquet(directory / POPULAR_FILE)
    (directory / METADATA_FILE).write_text(json.dumps(metadata, indent=2))


def load_artifacts(directory):
    """Read what save_artifacts wrote.

    Returns a dict: model (lightgbm Booster), neighbors (NeighborTable), transitions (TransitionTable),
    products (dict, as product_stats gives it), popular (list of product ids, most popular first),
    metadata (dict, with the feature names).
    """
    return {
        "popular": pl.read_parquet(directory / POPULAR_FILE)["product_id"].to_list(),
        "model": lgb.Booster(model_file=str(directory / MODEL_FILE)),
        "neighbors": NeighborTable(pl.read_parquet(directory / NEIGHBORS_FILE)),
        "transitions": TransitionTable(pl.read_parquet(directory / TRANSITIONS_FILE)),
        "products": product_dict(pl.read_parquet(directory / PRODUCTS_FILE)),
        "metadata": json.loads((directory / METADATA_FILE).read_text()),
    }
