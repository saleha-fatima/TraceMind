
import time

from app.retrieval.dense import dense_retrieval
from app.retrieval.sparse import sparse_retrieval
from app.retrieval.fusion import reciprocal_rank_fusion


QUERIES = [
    "Why does my GPU run out of memory?",
    "SQLSTATE 40P01",
    "Docker container OOMKilled with exit code 137",
    "How to prevent blocking the FastAPI event loop?",
    "Lambda task timed out after 300 seconds"
]


def main():

    for query in QUERIES:

        start = time.perf_counter()

        dense_results = dense_retrieval(query)

        sparse_results = sparse_retrieval(query)

        fused_results = reciprocal_rank_fusion(
            {
                "dense": dense_results,
                "sparse": sparse_results
            },
            top_k=5
        )

        elapsed = time.perf_counter() - start

        print("\n" + "=" * 80)
        print("Query:", query)
        print(f"Retrieval time: {elapsed:.4f}s")

        print("Dense candidates:", len(dense_results))
        print("Sparse candidates:", len(sparse_results))

        for rank, result in enumerate(
            fused_results,
            start=1
        ):

            print(f"\n--- Rank {rank} ---")
            print("Chunk ID:", result["chunk_id"])
            print("Title:", result["title"])

            print(
                "RRF Score:",
                round(result["rrf_score"], 6)
            )

            print(
                "Original ranks:",
                result["retrieval_ranks"]
            )

            print(
                "Original scores:",
                result["retrieval_scores"]
            )

            print("Content:\n", result["content"])


if __name__ == "__main__":
    main()
