# this pipeline to execute both retrievals concurrently
import time

from concurrent.futures import ThreadPoolExecutor

from app.config import settings
from app.schemas.retrieval import RetrievalFilters

from app.retrieval.dense import dense_retrieval
from app.retrieval.sparse import sparse_retrieval
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.ce_reranker import rerank_results


def timed_execution(function, *args, **kwargs):

    start = time.perf_counter()

    result = function(*args, **kwargs)

    elapsed = time.perf_counter() - start

    return result, elapsed


def hybrid_retrieval(
    query,
    top_k=None,
    filters: RetrievalFilters | None = None,
    use_reranking=True,
    parallel=True
):

    if top_k is None:
        top_k = settings.FINAL_TOP_K

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    if not query.strip():
        raise ValueError("Query cannot be empty")

    total_start = time.perf_counter()

    retrieval_start = time.perf_counter()

    # Stage 1: Initial retrieval

    if parallel:

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            dense_future = executor.submit(
                timed_execution,
                dense_retrieval,
                query,
                filters=filters
            )

            sparse_future = executor.submit(
                timed_execution,
                sparse_retrieval,
                query,
                filters=filters
            )

            dense_results, dense_time = (
                dense_future.result()
            )

            sparse_results, sparse_time = (
                sparse_future.result()
            )

    else:

        dense_results, dense_time = timed_execution(
            dense_retrieval,
            query,
            filters=filters
        )

        sparse_results, sparse_time = timed_execution(
            sparse_retrieval,
            query,
            filters=filters
        )

    retrieval_time = (
        time.perf_counter() - retrieval_start
    )

    # Stage 2: Rank fusion

    fused_results, fusion_time = timed_execution(
        reciprocal_rank_fusion,
        {
            "dense": dense_results,
            "sparse": sparse_results
        },
        top_k=max(settings.RRF_TOP_K, top_k)
    )

    # Stage 3: Optional reranking

    reranking_time = 0.0

    if use_reranking:

        final_results, reranking_time = (
            timed_execution(
                rerank_results,
                query,
                fused_results,
                top_k=top_k
            )
        )

    else:

        final_results = fused_results[:top_k]

    total_time = time.perf_counter() - total_start

    return {

        "query": query,

        "filters": (
            filters.model_dump(exclude_none=True)
            if filters else {}
        ),

        "results": final_results,

        "statistics": {

            "dense_candidates": len(dense_results),

            "sparse_candidates": len(sparse_results),

            "fused_candidates": len(fused_results),

            "final_candidates": len(final_results),

            "reranking_enabled": use_reranking,

            "parallel_enabled": parallel,

            "latency_ms": {

                "dense": round(dense_time * 1000, 2),

                "sparse": round(sparse_time * 1000, 2),

                "retrieval": round(
                    retrieval_time * 1000, 2
                ),

                "fusion": round(fusion_time * 1000, 2),

                "reranking": round(
                    reranking_time * 1000, 2
                ),

                "total": round(total_time * 1000, 2)
            }
        }
    }
