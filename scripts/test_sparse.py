
import time

from app.retrieval.sparse import sparse_retrieval


QUERIES = [
    "GPU_OOM",
    "SQLSTATE 40P01",
    "OOMKilled exit code 137",
    "state_dict size mismatch",
    "HTTP 422 validation error",
    "FastAPI event loop blocked",
    "Lambda task timed out"
]


def main():

    for query in QUERIES:

        start = time.perf_counter()

        results = sparse_retrieval(
            query,
            top_k=3
        )

        elapsed = time.perf_counter() - start

        print("\n" + "=" * 80)

        print("Query:", query)
        print(f"Retrieval time: {elapsed:.4f}s")

        for rank, result in enumerate(
            results,
            start=1
        ):

            print(f"\n--- Rank {rank} ---")

            print("Chunk ID:", result["chunk_id"])
            print("Title:", result["title"])
            print("Source:", result["source"])

            print(
                "BM25 Score:",
                round(result["bm25_score"], 4)
            )

            print("Content:\n", result["content"])


if __name__ == "__main__":
    main()
