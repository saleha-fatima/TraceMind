
import time

from app.retrieval.dense import dense_retrieval


QUERIES = [
    "Why does my GPU run out of memory during concurrent inference?",
    "How can I prevent blocking the FastAPI event loop?",
    "PostgreSQL connection pool exhausted",
    "Docker container terminated with exit code 137",
    "How can I troubleshoot AWS Lambda timeouts?"
]


def main():

    for query in QUERIES:

        start = time.perf_counter()

        results = dense_retrieval(query, top_k=3)

        elapsed = time.perf_counter() - start

        print("\n" + "=" * 80)
        print("Query:", query)
        print(f"Retrieval time: {elapsed:.3f}s")

        for rank, result in enumerate(results, start=1):

            print(f"\n--- Rank {rank} ---")
            print("Chunk ID:", result["chunk_id"])
            print("Title:", result["title"])
            print("Source:", result["source"])
            print("Source type:", result["source_type"])
            print("Similarity:", round(result["similarity"], 4))
            print("Content:\n", result["content"])


if __name__ == "__main__":
    main()
