import pytest

from realtime_recsys.metrics import ndcg_at_k, recall_at_k


def test_recall_is_1_when_the_answer_is_in_the_top_k():
    recommended = [10, 11, 12, 13, 14, 15, 16, 17, 18, 19]

    assert recall_at_k(recommended, [12]) == 1.0


def test_recall_is_0_when_the_answer_is_below_the_top_k():
    recommended = list(range(100, 111))

    assert recall_at_k(recommended, [110], k=10) == 0.0


def test_recall_with_two_answers_and_one_found():
    assert recall_at_k([1, 2, 3], [2, 9], k=3) == 0.5


def test_ndcg_is_1_when_the_answer_is_first():
    assert ndcg_at_k([5, 6, 7], [5], k=3) == pytest.approx(1.0)


def test_ndcg_when_the_answer_is_third():
    # 1 / log2(3 + 1) = 0.5
    assert ndcg_at_k([1, 2, 5], [5], k=3) == pytest.approx(0.5)


def test_ndcg_is_0_when_the_answer_is_not_in_the_list():
    assert ndcg_at_k([1, 2, 3], [9], k=3) == 0.0


def test_ndcg_with_two_answers_and_one_found_in_second_place():
    # found: 1 / log2(2 + 1) = 0.6309; ideal: 1 + 0.6309 = 1.6309; 0.6309 / 1.6309 = 0.3869
    assert ndcg_at_k([1, 2, 3], [2, 9], k=3) == pytest.approx(0.3869, abs=1e-4)


def test_metrics_reject_empty_answers():
    with pytest.raises(ValueError):
        recall_at_k([1, 2, 3], [])
    with pytest.raises(ValueError):
        ndcg_at_k([1, 2, 3], [])
