"""The recommender used by the service: the visitor's products in, 10 recommendations out.

It runs the measured pipeline: item-CF candidates -> features (features_for_visitor, the same code as
training) -> LightGBM scores -> top 10. Free places are filled with popular products (decision 0039).
"""

import numpy as np

from realtime_recsys.artifacts import load_artifacts
from realtime_recsys.ranker_features import features_for_visitor


class Recommender:
    def __init__(self, model, neighbors, transitions, products, popular, features):
        self.model = model
        self.neighbors = neighbors
        self.transitions = transitions
        self.products = products
        self.popular = popular
        self.features = list(features)

    @classmethod
    def from_directory(cls, directory):
        """Load the files written by export_artifacts.py (decision 0038)."""
        a = load_artifacts(directory)
        return cls(
            a["model"],
            a["neighbors"],
            a["transitions"],
            a["products"],
            a["popular"],
            a["metadata"]["features"],
        )

    def recommend(self, items, k=10):
        """k recommendations for a visitor whose viewed products are `items` (oldest first).

        Ranked by the model score, ties broken by the smaller product id (as in evaluation).
        Products the visitor already saw are never recommended.
        Returns a list of dicts: product_id, score (None for popular), source ("ranker" or "popular").
        """
        result = []
        if items:
            values = features_for_visitor(
                items, self.neighbors, self.products, transitions=self.transitions
            )
            if values["candidate"]:
                # float32, like the training and evaluation rows (ranker_rows), so scores match them.
                matrix = np.column_stack([values[name] for name in self.features]).astype(
                    np.float32
                )
                scores = self.model.predict(matrix)
                order = sorted(
                    zip(values["candidate"], scores.tolist()), key=lambda cs: (-cs[1], cs[0])
                )
                result = [{"product_id": c, "score": s, "source": "ranker"} for c, s in order[:k]]

        taken = set(items) | {r["product_id"] for r in result}
        for product in self.popular:
            if len(result) >= k:
                break
            if product not in taken:
                result.append({"product_id": product, "score": None, "source": "popular"})
                taken.add(product)
        return result
