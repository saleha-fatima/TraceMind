
import json
import time

from app.workflows.retriever import retrieve_evidence
from app.workflows.evaluator import evaluate_evidence


TEST_CASES = [

    {
        "name": "Expected sufficient evidence",
        "query": "How can PostgreSQL deadlocks be prevented?"
    },

    {
        "name": "Expected partial or insufficient evidence",
        "query": (
            "What was the exact GPU memory usage "
            "of my inference server yesterday?"
        )
    },

    {
        "name": "Expected insufficient evidence",
        "query": (
            "How do I configure Kubernetes "
            "horizontal pod autoscaling?"
        )
    },

    {
        "name": "Empty retrieval results",
        "query": "How do I resolve a database timeout?",
        "filters": {
            "service": "nonexistent-service"
        }
    }
]


def main():

    for case in TEST_CASES:

        state = {
            "query": case["query"],
            "retrieval_query": case["query"],
            "filters": case.get("filters", {}),
            "retry_count": 0
        }

        start = time.perf_counter()

        # Simulate LangGraph state updates
        state.update(
            retrieve_evidence(state)
        )

        retrieval_time = (
            time.perf_counter() - start
        ) * 1000

        start = time.perf_counter()

        state.update(
            evaluate_evidence(state)
        )

        evaluation_time = (
            time.perf_counter() - start
        ) * 1000

        print("\n" + "=" * 80)

        print("Test:", case["name"])
        print("Query:", state["query"])

        print("\nRetrieved chunks:")

        for chunk in state["retrieved_chunks"]:

            print(
                chunk["chunk_id"],
                "|",
                chunk["title"]
            )

        print("\nEvidence evaluation:")

        print(json.dumps({
            "status": state["evidence_status"],
            "reason": state["evidence_reason"],
            "relevant_chunk_ids": (
                state["relevant_chunk_ids"]
            ),
            "missing_information": (
                state["missing_information"]
            )
        }, indent=4))

        print(
            f"\nRetrieval latency: "
            f"{retrieval_time:.2f} ms"
        )

        print(
            f"Evaluation latency: "
            f"{evaluation_time:.2f} ms"
        )

        if case["name"] == "Empty retrieval results":

            assert not state["retrieved_chunks"]

            assert (
                state["evidence_status"]
                == "insufficient"
            )


if __name__ == "__main__":
    main()
