
import json
import time

from app.workflows.graph import run_workflow

# {
#         "name": "Technical Q&A",
#         "query": (
#             "How can PostgreSQL deadlocks be prevented?"
#         ),
#         "expected_route": "technical_qa"
#     },
#
#     {
#         "name": "GPU incident",
#         "query": (
#             "Investigate the demo inference-api logs "
#             "for GPU memory failures."
#         ),
#         "expected_route": "investigation"
#     },

TEST_CASES = [
    {
        "name": "Database incident",
        "query": (
            "Investigate the demo database-service "
            "connection timeout errors."
        ),
        "expected_route": "investigation"
    },

    {
        "name": "Lambda incident",
        "query": (
            "Investigate why the demo video-processor "
            "Lambda function timed out."
        ),
        "expected_route": "investigation"
    },

    {
        "name": "Insufficient evidence",
        "query": (
            "Investigate the demo payment-service "
            "failure for request REQ-9999."
        ),
        "expected_route": "investigation"
    },

    {
        "name": "Out of scope",
        "query": "Who invented the telephone?",
        "expected_route": "out_of_scope"
    }
]


def main():

    passed = 0

    for case in TEST_CASES:

        print("\n" + "=" * 80)

        print("Test:", case["name"])

        print("Query:", case["query"])

        start = time.perf_counter()

        try:

            result = run_workflow(case["query"])

        except Exception as error:

            print("Execution failed:", str(error))

            continue

        latency = (
            time.perf_counter() - start
        ) * 1000

        route = result["route"]

        route_correct = (
            route == case["expected_route"]
        )

        passed += int(route_correct)

        print("Expected route:", case["expected_route"])

        print("Actual route:", route)

        print("Routing correct:", route_correct)

        print(f"Latency: {latency:.2f} ms")

        print("\nAnswer:")
        print(result.get("answer"))

        if route == "investigation":

            print("\nInvestigation statistics:")

            print(json.dumps(
                result.get("investigation_statistics"),
                indent=2
            ))

            print("\nStop reason:")

            print(result.get(
                "investigation_stop_reason"
            ))

        elif route == "technical_qa":

            print("\nRetrieval attempts:")

            print(len(
                result.get("retrieval_history", [])
            ))

        print("\nCitations:")

        print(json.dumps(
            result.get("citations", []),
            indent=2
        ))

    print("\n" + "=" * 80)

    print(
        f"Routing accuracy: "
        f"{passed}/{len(TEST_CASES)}"
    )


if __name__ == "__main__":

    main()
