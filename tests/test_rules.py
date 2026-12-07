from realtime_recsys.rules import diversify

# Products 1-12 are phones (category 1); 20 and 30 are accessories (category 2 and 3).
CATEGORY = {**{p: 1 for p in range(1, 13)}, 20: 2, 30: 3}


def test_two_other_categories_take_the_last_places():
    ranked = list(range(1, 13)) + [20, 30]

    result = diversify(ranked, CATEGORY, k=10, other_slots=2)

    # the first 8 phones stay; 20 and 30 are promoted over phones 9-12
    assert result == [1, 2, 3, 4, 5, 6, 7, 8, 20, 30]


def test_list_with_enough_variety_is_unchanged():
    ranked = [1, 20, 2, 30, 3, 4, 5, 6, 7, 8, 9, 10]

    assert diversify(ranked, CATEGORY, k=10, other_slots=2) == ranked[:10]


def test_one_other_category_needed_and_order_kept():
    ranked = [1, 2, 3, 4, 5, 6, 7, 20, 8, 9, 30, 10]

    result = diversify(ranked, CATEGORY, k=10, other_slots=2)

    # 20 is already in the first 8; one more: 30 is promoted, and 8 keeps the other free place
    assert result == [1, 2, 3, 4, 5, 6, 7, 20, 8, 30]


def test_not_enough_other_products_fills_in_ranker_order():
    ranked = list(range(1, 13))

    assert diversify(ranked, CATEGORY, k=10, other_slots=2) == list(range(1, 11))


def test_short_and_empty_lists():
    assert diversify([1, 20], CATEGORY) == [1, 20]
    assert diversify([], CATEGORY) == []
