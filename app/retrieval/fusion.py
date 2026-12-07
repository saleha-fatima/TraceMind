
from app.config import settings


def reciprocal_rank_fusion(
    ranked_results,
    top_k=None,
    k=None
):

    if top_k is None:
        top_k = settings.RRF_TOP_K

    if k is None:
        k = settings.RRF_K

    if top_k <= 0 or k < 0:
        raise ValueError("Invalid RRF parameters")

    fused_results = {}

    for retriever_name, results in ranked_results.items():

        seen = set()

        for rank, result in enumerate(results, start=1):

            chunk_id = result["chunk_id"]

            # Prevent duplicate contributions
            # from the same retriever
            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            if chunk_id not in fused_results:

                fused_results[chunk_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "retrieval_ranks": {},
                    "retrieval_scores": {}
                }

            fused_results[chunk_id]["rrf_score"] += ( 1 / (k + rank))

            fused_results[chunk_id]["retrieval_ranks"][retriever_name] = rank

            fused_results[chunk_id]["retrieval_scores"][retriever_name] = result.get(
                "similarity",
                result.get("bm25_score"))

    ranked_chunks = sorted(
        fused_results.values(),
        key=lambda result: (-result["rrf_score"],result["chunk_id"]))

    return ranked_chunks[:top_k]
