
import json

from app.retrieval.hybrid import hybrid_retrieval
from app.retrieval.filters import matches_filters
from app.schemas.retrieval import RetrievalFilters

from app.ingestion.embedder import get_embedding_model
from app.retrieval.sparse import get_bm25_index
from app.retrieval.ce_reranker import get_reranker_model


TEST_CASES = [

    {
        "name": "Unfiltered hybrid retrieval",
        "query": "GPU out of memory during inference",
        "filters": None
    },

    {
        "name": "PostgreSQL documentation only",
        "query": "How to resolve database deadlocks?",
        "filters": RetrievalFilters(
            source="postgresql",
            source_type="technical_documentation"
        )
    },

    {
        "name": "Historical incidents only",
        "query": "Database connection timeout",
        "filters": RetrievalFilters(
            source_type="historical_incident"
        )
    },

    {
        "name": "Critical incidents only",
        "query": "GPU memory exhausted",
        "filters": RetrievalFilters(
            source_type="historical_incident",
            severity="critical"
        )
    },

    {
        "name": "Exact error code filter",
        "query": "Database connections exhausted",
        "filters": RetrievalFilters(
            error_code="DB_POOL_EXHAUSTED"
        )
    },

    {
        "name": "Nonexistent service",
        "query": "API timeout",
        "filters": RetrievalFilters(
            service="nonexistent-service"
        )
    }
]


def main():

    print("Initializing retrieval components...")

    get_embedding_model()
    get_bm25_index()
    get_reranker_model()

    # Warm up inference and retrieval

    hybrid_retrieval("API timeout")

    for case in TEST_CASES:

        print("\n" + "=" * 80)

        print("Test:", case["name"])
        print("Query:", case["query"])

        response = hybrid_retrieval(
            query=case["query"],
            filters=case["filters"]
        )

        print("Filters:", response["filters"])

        results = response["results"]

        if not results:
            print("\nNo matching results found.")

        for rank, result in enumerate(
            results,
            start=1
        ):

            print(f"\n--- Rank {rank} ---")

            print("Chunk ID:", result["chunk_id"])
            print("Title:", result["title"])
            print("Source:", result["source"])
            print("Type:", result["source_type"])

            print(
                "Reranker score:",
                round(result["reranker_score"], 4)
            )

            assert matches_filters(
                result,
                case["filters"]
            ), "Metadata filtering failed"

        assert len(results) <= 5

        assert len({
            result["chunk_id"]
            for result in results
        }) == len(results), "Duplicate chunks found"

        if case["name"] == "Nonexistent service":
            assert not results

        if case["name"] == "Exact error code filter":

            assert results, "Expected incident missing"

            assert all(
                result["document_id"] == "INC-003"
                for result in results
            )

        print("\nStatistics:")

        print(
            json.dumps(
                response["statistics"],
                indent=4
            )
        )

        print("\nAssertions passed.")

    print("\nAll integration tests passed.")


if __name__ == "__main__":
    main()
