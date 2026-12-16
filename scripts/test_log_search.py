
import time

from pydantic import ValidationError

from app.schemas.logs import LogSearchFilters
from app.database.log_repository import (
    search_application_logs
)


TEST_CASES = [

    {
        "name": "Latest application errors",
        "filters": {
            "level": "ERROR",
            "limit": 5
        }
    },

    {
        "name": "Inference API errors",
        "filters": {
            "service": "inference_api",
            "level": "ERROR"
        }
    },

    {
        "name": "Request tracing",
        "filters": {
            "request_id": "REQ-0001"
        }
    },

    {
        "name": "Exact error code",
        "filters": {
            "error_code": "GPU_OOM"
        }
    },

    {
        "name": "Keyword search",
        "filters": {
            "keyword": "CUDA"
        }
    },

    {
        "name": "Time-range search",
        "filters": {
            "start_time": "2026-12-01T07:55:00Z",
            "end_time": "2026-12-01T08:05:00Z",
            "service": "inference-api"
        }
    },

    {
        "name": "Nonexistent service",
        "filters": {
            "service": "nonexistent-service"
        }
    },

    {
        "name": "SQL injection attempt",
        "filters": {
            "service": "' OR 1=1 --"
        }
    }
]


def main():

    for case in TEST_CASES:

        print("\n" + "=" * 80)
        print("Test:", case["name"])

        filters = LogSearchFilters(
            **case["filters"]
        )

        start = time.perf_counter()

        logs = search_application_logs(filters)

        latency = (
            time.perf_counter() - start
        ) * 1000

        print("Filters:", case["filters"])
        print("Logs returned:", len(logs))
        print(f"Latency: {latency:.2f} ms")

        for log in logs[:5]:

            print(
                f"\n{log['log_id']} | "
                f"{log['timestamp']} | "
                f"{log['service']} | "
                f"{log['level']}"
            )

            print("Message:", log["message"])
            print("Request ID:", log["request_id"])
            print("Error code:", log["error_code"])

        # Validate result limit

        assert len(logs) <= filters.limit

        # Validate exact-match filters

        for log in logs:

            for field in [
                "service",
                "level",
                "request_id",
                "error_code"
            ]:

                expected = getattr(filters, field)

                if expected is not None:
                    assert log[field] == expected

            if filters.keyword:

                assert (
                    filters.keyword.lower()
                    in log["message"].lower()
                )

        if case["name"] in [
            "Nonexistent service",
            "SQL injection attempt"
        ]:

            assert len(logs) == 0

        else:

            assert len(logs) > 0

        print("\nAssertions passed.")

    # Test schema validation

    invalid_filters = [
        {"limit": 1000},
        {"level": "INVALID"},
        {
            "start_time": "2026-12-02T08:00:00Z",
            "end_time": "2026-12-01T08:00:00Z"
        },
        {"start_time": "2026-12-01T08:00:00"}
    ]

    for arguments in invalid_filters:

        try:

            LogSearchFilters(**arguments)

        except ValidationError:

            print(
                "\nCorrectly rejected:",
                arguments
            )

        else:

            raise AssertionError(
                "Invalid filters were accepted"
            )

    print("\nAll log search tests passed.")


if __name__ == "__main__":
    main()
