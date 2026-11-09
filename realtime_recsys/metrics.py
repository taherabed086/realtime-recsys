import math


def recall_at_k(recommended, relevant, k=10):
    if not relevant:
        raise ValueError("relevant must not be empty.")
    hits = len(set(recommended[:k]) & set(relevant))
    return hits / len(set(relevant))


def ndcg_at_k(recommended, relevant, k=10):
    if not relevant:
        raise ValueError("relevant must not be empty.")
    relevant = set(relevant)
    dcg = sum(1 / math.log2(i + 2) for i, item in enumerate(recommended[:k]) if item in relevant)
    ideal_dcg = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return dcg / ideal_dcg
