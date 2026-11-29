from realtime_recsys.metrics import ndcg_at_k, recall_at_k


def evaluate_fixed_list(cases, recommended, k=10):
    """Average Recall@k and NDCG@k when every case gets the same recommended list.

    cases needs the column answer (one product id per case).
    recommended is a list of product ids, for example the output of popular_items.
    Returns a dict: {"recall": ..., "ndcg": ...}.
    """
    recalls = []
    ndcgs = []

    # Go over the answer of every case, one by one.
    for answer in cases["answer"]:
        # The metric functions expect a LIST of correct products. Here the list has one product.
        relevant = [answer]

        # The Recall@k of this case: 1 if the answer is in the list, 0 if not.
        recalls.append(recall_at_k(recommended, relevant, k))

        # The NDCG@k of this case: 1 / log2(rank + 1) if the answer is in the list, else 0.
        ndcgs.append(ndcg_at_k(recommended, relevant, k))

    # The average over all cases: the sum divided by the number of cases.
    return {"recall": sum(recalls) / len(recalls), "ndcg": sum(ndcgs) / len(ndcgs)}
