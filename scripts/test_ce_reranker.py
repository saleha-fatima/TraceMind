
import time

from app.retrieval.dense import dense_retrieval
from app.retrieval.sparse import sparse_retrieval
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.ce_reranker import rerank_results


QUERIES = [
    "Why does my GPU run out of memory during concurrent inference?",
    "SQLSTATE 40P01",
    "Docker container OOMKilled with exit code 137",
    "How can I prevent blocking the FastAPI event loop?",
    "Lambda task timed out after 300 seconds"
]


def main():

    for query in QUERIES:

        dense_results = dense_retrieval(query)

        sparse_results = sparse_retrieval(query)

        fused_results = reciprocal_rank_fusion({
            "dense": dense_results,
            "sparse": sparse_results
        })

        start = time.perf_counter()

        reranked_results = rerank_results(
            query,
            fused_results
        )

        elapsed = time.perf_counter() - start

        print("\n" + "=" * 80)
        print("Query:", query)

        print("\n--- Before Reranking ---")

        for rank, result in enumerate(
            fused_results[:5],
            start=1
        ):

            print(
                f"{rank}. {result['chunk_id']} "
                f"| RRF: {result['rrf_score']:.6f} "
                f"| {result['title']}"
            )

        print("\n--- After Reranking ---")

        for rank, result in enumerate(
            reranked_results,
            start=1
        ):

            print(
                f"{rank}. {result['chunk_id']} "
                f"| Previous rank: {result['pre_rerank_rank']} "
                f"| Score: {result['reranker_score']:.4f} "
                f"| {result['title']}"
            )

        print(
            f"\nReranking latency: {elapsed:.4f}s"
        )


if __name__ == "__main__":
    main()
