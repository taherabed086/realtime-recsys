import polars as pl

from realtime_recsys.cases import build_cases


def make_events(rows):
    return pl.DataFrame(
        {
            "user_session": [r[0] for r in rows],
            "event_type": [r[1] for r in rows],
            "product_id": [r[2] for r in rows],
        }
    )


def test_input_stops_before_the_first_event_on_the_answer_product():
    events = make_events(
        [
            ("s1", "view", 101),
            ("s1", "view", 205),
            ("s1", "view", 300),
            ("s1", "view", 400),
            ("s1", "cart", 300),
        ]
    )

    cases = build_cases(events)

    assert cases.to_dicts() == [{"user_session": "s1", "input_items": [101, 205], "answer": 300}]


def test_session_without_cart_or_purchase_gives_no_case():
    events = make_events([("s1", "view", 101), ("s1", "view", 205)])

    assert build_cases(events).height == 0


def test_session_that_starts_on_the_answer_product_gives_no_case():
    events = make_events([("s1", "view", 300), ("s1", "view", 101), ("s1", "cart", 300)])

    assert build_cases(events).height == 0


def test_answer_is_the_first_cart_or_purchase_only():
    events = make_events(
        [
            ("s1", "view", 101),
            ("s1", "view", 300),
            ("s1", "cart", 300),
            ("s1", "view", 500),
            ("s1", "purchase", 500),
        ]
    )

    cases = build_cases(events)

    assert cases.to_dicts() == [{"user_session": "s1", "input_items": [101], "answer": 300}]


def test_purchase_only_answer_skips_earlier_carts():
    events = make_events(
        [
            ("s1", "view", 101),
            ("s1", "view", 300),
            ("s1", "cart", 300),
            ("s1", "view", 500),
            ("s1", "purchase", 500),
        ]
    )

    cases = build_cases(events, answer_types=("purchase",))

    # the answer is the purchased product 500; the input stops before its first touch
    assert cases.to_dicts() == [{"user_session": "s1", "input_items": [101, 300, 300], "answer": 500}]


def test_session_without_purchase_gives_no_purchase_case():
    events = make_events([("s1", "view", 101), ("s1", "cart", 300)])

    assert build_cases(events, answer_types=("purchase",)).height == 0


def test_first_touch_is_used_when_the_answer_product_is_viewed_twice():
    events = make_events(
        [
            ("s1", "view", 101),
            ("s1", "view", 300),
            ("s1", "view", 205),
            ("s1", "view", 300),
            ("s1", "purchase", 300),
        ]
    )

    cases = build_cases(events)

    assert cases["input_items"].to_list() == [[101]]


def test_sessions_mixed_in_the_table_are_kept_apart():
    events = make_events(
        [
            ("s1", "view", 1),
            ("s2", "view", 7),
            ("s1", "view", 2),
            ("s2", "view", 8),
            ("s1", "cart", 2),
            ("s2", "purchase", 8),
        ]
    )

    cases = build_cases(events).sort("user_session")

    assert cases.to_dicts() == [
        {"user_session": "s1", "input_items": [1], "answer": 2},
        {"user_session": "s2", "input_items": [7], "answer": 8},
    ]


def test_cases_come_sorted_by_session_on_every_run():
    # Many sessions, given in reverse order: the result must always be s000, s001, ...
    rows = []
    for i in reversed(range(200)):
        session = f"s{i:03d}"
        rows += [(session, "view", i), (session, "view", 1000 + i), (session, "cart", 2000 + i)]
    events = make_events(rows)

    expected = [f"s{i:03d}" for i in range(200)]
    for _ in range(5):
        cases = build_cases(events)
        assert cases["user_session"].to_list() == expected
        assert cases["input_items"].to_list()[0] == [0, 1000]
