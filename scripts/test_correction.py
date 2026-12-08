
import json
import time

from app.workflows.router import route_query
from app.workflows.retriever import retrieve_evidence
from app.workflows.evaluator import evaluate_evidence

from app.workflows.corrector import (rewrite_query,decide_after_evaluation)

from app.workflows.generator import (generate_answer,handle_out_of_scope)


QUERIES = [
    "How can PostgreSQL deadlocks be prevented?",

    "How can I prevent CUDA out of memory errors "
    "during concurrent inference?",

    "How can PostgreSQL deadlocks be prevented "
    "and what was the exact CPU usage of my "
    "database server yesterday?",

    "What is the exact GPU temperature "
    "of my server right now?",

    "What is the capital of France?"
]


def main():

    for query in QUERIES:

        start = time.perf_counter()

        state = {"query": query}

        state.update(route_query(state))

        print("\n" + "=" * 80)
        print("Query:", query)
        print("Route:", state["route"])

        if state["route"] == "out_of_scope":

            state.update(
                handle_out_of_scope(state)
            )

        else:

            while True:

                state.update(
                    retrieve_evidence(state)
                )

                state.update(
                    evaluate_evidence(state)
                )

                print(
                    "\nAttempt:",
                    state["retry_count"] + 1
                )

                print(
                    "Retrieval query:",
                    state["retrieval_query"]
                )

                print(
                    "Evidence status:",
                    state["evidence_status"]
                )

                print(
                    "Reason:",
                    state["evidence_reason"]
                )

                decision = decide_after_evaluation(
                    state
                )

                if decision == "generate":
                    break

                state.update(
                    rewrite_query(state)
                )

                print(
                    "Rewrite reason:",
                    state["rewrite_reason"]
                )

            state.update(
                generate_answer(state)
            )

        print("\nFINAL ANSWER:\n")
        print(state["answer"])

        print("\nCITATIONS:")

        print(json.dumps(
            state.get("citations", []),
            indent=4
        ))

        print(
            "\nTotal retries:",
            state.get("retry_count", 0)
        )

        print(
            f"Total latency: "
            f"{time.perf_counter() - start:.2f}s"
        )


if __name__ == "__main__":
    main()
