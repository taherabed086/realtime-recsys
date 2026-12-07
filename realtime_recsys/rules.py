"""Business rules applied to the ranked list (phase 7, step b of decision 0034).

Serving uses the same functions, so the measured effect is the effect in production.
"""


def diversify(ranked, category_of, k=10, other_slots=2):
    """Keep the first k - other_slots products; make sure `other_slots` places go to other categories.

    ranked: product ids in ranker order (best first), longer than k if possible.
    category_of: dict product id -> category id.
    "Other" means a category different from the category of the first product.
    If the first k - other_slots already hold enough other-category products, the list is unchanged.
    Otherwise the best-ranked other-category products below them take the free places;
    if there are not enough, the free places are filled in ranker order.
    """
    if not ranked:
        return []
    keep = ranked[: k - other_slots]
    main = category_of.get(ranked[0])
    needed = other_slots - sum(category_of.get(p) != main for p in keep)

    rest = ranked[k - other_slots :]
    picked = [p for p in rest if category_of.get(p) != main][: max(needed, 0)]
    for product in rest:
        if len(keep) + len(picked) >= k:
            break
        if product not in picked:
            picked.append(product)

    # The free places keep the ranker order among themselves.
    position = {product: i for i, product in enumerate(rest)}
    return keep + sorted(picked[: k - len(keep)], key=position.get)
