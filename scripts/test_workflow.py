
import json
import time

from app.config import settings
from app.workflows.graph import run_workflow


TEST_CASES = [

    {
        "name": "Technical Q&A",
        "query": "How can PostgreSQL deadlocks be prevented?"
    },

    {
        "name": "Incident investigation",
        "query": (
            "My inference API crashes when multiple "
            "users send requests simultaneously."
        )
    },

    {
        "name": "Partial evidence",
        "query": (
            "How can PostgreSQL deadlocks be prevented "
            "and what was my database CPU usage yesterday?"
        )
    },

    {
        "name": "Insufficient evidence",
        "query": (
            "What is the exact GPU temperature "
            "of my server right now?"
        )
    },

    {
        "name": "Metadata filtering",
        "query": "How can database deadlocks be prevented?",
        "filters": {
            "source": "postgresql",
            "source_type": "technical_documentation"
        }
    },

    {
        "name": "Out of scope",
        "query": "What is the capital of France?"
    }
]


def main():

    for case in TEST_CASES:

        print("\n" + "=" * 80)

        print("Test:", case["name"])
        print("Query:", case["query"])

        start = time.perf_counter()

        result = run_workflow(
            query=case["query"],
            filters=case.get("filters")
        )

        elapsed = time.perf_counter() - start

        print("\nRoute:", result["route"])

        print(
            "Routing reason:",
            result["routing_reason"]
        )

        print(
            "Evidence status:",
            result.get("evidence_status", "N/A")
        )

        print(
            "Retries:",
            result.get("retry_count", 0)
        )

        print("\nRETRIEVAL HISTORY:")

        for attempt in result.get(
            "retrieval_history", []
        ):

            print(
                f"\nAttempt {attempt['attempt']}"
            )

            print("Query:", attempt["query"])
            print("Top K:", attempt["top_k"])

            print(
                "Retrieved:",
                attempt["retrieved_count"]
            )

            print(
                "Combined evidence:",
                attempt["merged_count"]
            )

        print("\nFINAL ANSWER:\n")
        print(result["answer"])

        print("\nCITATIONS:")

        print(json.dumps(
            result.get("citations", []),
            indent=4
        ))

        print(f"\nTotal latency: {elapsed:.2f}s")

        # Validate workflow behavior

        retries = result.get("retry_count", 0)

        assert retries <= settings.MAX_RETRIEVAL_RETRIES

        assert result["answer"].strip()

        if result["route"] == "out_of_scope":

            assert not result["retrieval_history"]
            assert not result["citations"]

        else:

            assert len(
                result["retrieval_history"]
            ) == retries + 1

        valid_chunk_ids = {
            chunk["chunk_id"]
            for chunk in result.get(
                "retrieved_chunks", []
            )
        }

        assert all(
            citation["chunk_id"] in valid_chunk_ids
            for citation in result.get("citations", [])
        )

        if case["name"] == "Out of scope":
            assert result["route"] == "out_of_scope"

        print("\nWorkflow assertions passed.")

    print("\nAll workflow tests completed.")


if __name__ == "__main__":
    main()
