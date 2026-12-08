
def precision_at_k(retrieved, relevant, k=5):

    retrieved = retrieved[:k]

    relevant_count = len(
        set(retrieved) & set(relevant)
    )

    return relevant_count / k


def recall_at_k(retrieved, relevant, k=5):

    retrieved = retrieved[:k]

    if not relevant:
        return 0.0

    relevant_count = len(
        set(retrieved) & set(relevant)
    )

    return relevant_count / len(set(relevant))


def reciprocal_rank(retrieved, relevant):

    relevant = set(relevant)

    for rank, document_id in enumerate(
        retrieved,
        start=1
    ):

        if document_id in relevant:
            return 1 / rank

    return 0.0
