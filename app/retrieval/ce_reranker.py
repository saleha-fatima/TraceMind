
from functools import lru_cache

from sentence_transformers import CrossEncoder

from app.config import settings


@lru_cache(maxsize=1)
def get_reranker_model():

    model = CrossEncoder(
        settings.RERANKER_MODEL,
        max_length=settings.RERANKER_MAX_LENGTH
    )

    return model


def rerank_results(query, candidates, top_k=None):

    if top_k is None:
        top_k = settings.FINAL_TOP_K

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    if not candidates:
        return []

    model = get_reranker_model()

    # Prepare query-document pairs
    pairs = [
        (query, candidate["content"])
        for candidate in candidates
    ]

    # Evaluate relevance in batches
    scores = model.predict(
        pairs,
        batch_size=settings.RERANKER_BATCH_SIZE,
        show_progress_bar=False
    )

    reranked_results = []

    for rank, (candidate, score) in enumerate(
        zip(candidates, scores),
        start=1
    ):

        reranked_results.append({
            **candidate,
            "reranker_score": float(score),
            "pre_rerank_rank": rank
        })

    reranked_results.sort(
        key=lambda result: result["reranker_score"],
        reverse=True
    )

    return reranked_results[:top_k]
