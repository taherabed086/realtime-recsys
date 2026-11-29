import polars as pl
from pytest import approx

from realtime_recsys.evaluate import evaluate_fixed_list


def make_cases(answers):
    return pl.DataFrame({"answer": answers})


def test_average_over_cases_found_at_rank_3_missing_and_found_at_rank_10():
    cases = make_cases([3, 50, 10])
    recommended = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

    result = evaluate_fixed_list(cases, recommended, k=10)

    # Recall: (1 + 0 + 1) / 3
    assert result["recall"] == approx(2 / 3)
    # NDCG: (1/log2(4) + 0 + 1/log2(11)) / 3 = (0.5 + 0 + 0.2891) / 3
    assert result["ndcg"] == approx(0.2630, abs=1e-4)


def test_every_answer_is_first_in_the_list_gives_perfect_scores():
    cases = make_cases([7, 7])

    result = evaluate_fixed_list(cases, [7, 1, 2], k=3)

    assert result["recall"] == approx(1.0)
    assert result["ndcg"] == approx(1.0)


def test_no_answer_in_the_list_gives_zero():
    cases = make_cases([50, 60])

    result = evaluate_fixed_list(cases, [1, 2, 3], k=3)

    assert result["recall"] == 0
    assert result["ndcg"] == 0


def test_only_the_first_k_items_of_the_list_count():
    cases = make_cases([3])

    result = evaluate_fixed_list(cases, [1, 2, 3], k=2)

    assert result["recall"] == 0
