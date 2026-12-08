
import time

from app.workflows.router import route_query


TEST_CASES = [
    (
        "How does FastAPI handle asynchronous requests?",
        "technical_qa"
    ),
    (
        "What causes CUDA out of memory errors?",
        "technical_qa"
    ),
    (
        "My inference API crashes under concurrent requests.",
        "investigation"
    ),
    (
        "Our database service keeps returning connection timeouts.",
        "investigation"
    ),
    (
        "How can I prevent PostgreSQL deadlocks?",
        "technical_qa"
    ),
    (
        "My Docker container suddenly exits with code 137.",
        "investigation"
    ),
    (
        "What is the capital of France?",
        "out_of_scope"
    ),
    (
        "Hello, how are you?",
        "out_of_scope"
    )
]


def main():

    correct = 0

    for query, expected_route in TEST_CASES:

        start = time.perf_counter()

        result = route_query({
            "query": query
        })

        latency = (
            time.perf_counter() - start
        ) * 1000

        predicted = result["route"]

        passed = predicted == expected_route

        correct += int(passed)

        print("\n" + "=" * 70)

        print("Query:", query)
        print("Expected:", expected_route)
        print("Predicted:", predicted)
        print("Reason:", result["routing_reason"])
        print(f"Latency: {latency:.2f} ms")
        print("Status:", "PASS" if passed else "FAIL")

    accuracy = correct / len(TEST_CASES)

    print(f"\nRouting accuracy: {accuracy:.2%}")


if __name__ == "__main__":
    main()
