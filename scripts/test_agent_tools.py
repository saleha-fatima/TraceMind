
import json

from app.tools.registry import TOOL_REGISTRY


TEST_CASES = [

    (
        "search_logs",
        {
            "service": "inference-api",
            "level": "ERROR",
            "limit": 5
        }
    ),

    (
        "search_logs",
        {
            "request_id": "REQ-0001"
        }
    ),

    (
        "search_historical_incidents",
        {
            "query": "GPU_OOM concurrent inference",
            "source": "pytorch",
            "top_k": 3
        }
    ),

    (
        "search_technical_docs",
        {
            "query": "CUDA GPU memory management",
            "source": "pytorch",
            "top_k": 3
        }
    )
]


def main():

    for tool_name, arguments in TEST_CASES:

        print("\n" + "=" * 80)

        print("Tool:", tool_name)
        print("Arguments:", arguments)

        selected_tool = TOOL_REGISTRY[tool_name]

        result = selected_tool.invoke(arguments)

        print(json.dumps(
            result,
            indent=2,
            default=str
        ))

        assert result["count"] > 0

        if tool_name == "search_logs":

            assert result["count"] == len(
                result["logs"]
            )

        else:

            assert result["count"] == len(
                result["chunks"]
            )

            assert all(
                chunk["source_type"]
                == result["source_type"]
                for chunk in result["chunks"]
            )

        print("\nAssertions passed.")

    print("\nAll tool tests completed.")


if __name__ == "__main__":
    main()
