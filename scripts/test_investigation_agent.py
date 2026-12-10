
import json

from langchain_core.messages import AIMessage

from app.config import settings

from app.workflows.investigation.graph import (
    build_investigation_graph,
    run_investigation
)


class MockAgentModel:

    def __init__(self, responses):

        self.responses = iter(responses)

    def invoke(self, messages):

        return next(self.responses)


def make_tool_call(name, args, call_id):

    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": call_id,
                "type": "tool_call"
            }
        ]
    )


def test_normal_investigation():

    mock_model = MockAgentModel([

        make_tool_call(
            "search_logs",
            {
                "service": "inference-api",
                "level": "ERROR",
                "limit": 5
            },
            "call_001"
        ),

        make_tool_call(
            "search_logs",
            {
                "request_id": "REQ-0001"
            },
            "call_002"
        ),

        make_tool_call(
            "search_historical_incidents",
            {
                "query": "GPU_OOM concurrent inference",
                "source": "pytorch",
                "top_k": 3
            },
            "call_003"
        ),

        make_tool_call(
            "search_technical_docs",
            {
                "query": "CUDA memory management",
                "source": "pytorch",
                "top_k": 3
            },
            "call_004"
        ),

        AIMessage(
            content="Evidence gathering completed."
        )
    ])

    graph = build_investigation_graph(
        model=mock_model
    )

    result = run_investigation(
        query=(
            "My inference API crashes during "
            "concurrent requests."
        ),
        graph=graph
    )

    print("\nNORMAL INVESTIGATION")

    print(json.dumps(
        result["tool_history"],
        indent=2
    ))

    print("Iterations:", result["iteration_count"])

    print("Tool calls:", result["tool_call_count"])

    print("Stop reason:", result["stop_reason"])

    assert result["tool_call_count"] == 4

    assert result["iteration_count"] == 4

    assert all(
        item["status"] == "success"
        for item in result["tool_history"]
    )


def test_duplicate_calls():

    arguments = {
        "service": "inference-api",
        "level": "ERROR"
    }

    mock_model = MockAgentModel([

        make_tool_call(
            "search_logs",
            arguments,
            "call_001"
        ),

        make_tool_call(
            "search_logs",
            arguments,
            "call_002"
        ),

        AIMessage(content="Finished.")
    ])

    graph = build_investigation_graph(
        model=mock_model
    )

    result = run_investigation(
        "Investigate inference errors.",
        graph=graph
    )

    print("\nDUPLICATE CALL TEST")

    print(json.dumps(
        result["tool_history"],
        indent=2
    ))

    assert result["tool_call_count"] == 1

    assert (
        result["tool_history"][1]["status"]
        == "rejected"
    )


def test_iteration_limit():

    responses = [

        make_tool_call(
            "search_logs",
            {
                "service": f"service-{index}",
                "limit": 1
            },
            f"call_{index}"
        )

        for index in range(
            settings.MAX_AGENT_ITERATIONS + 2
        )
    ]

    graph = build_investigation_graph(
        model=MockAgentModel(responses)
    )

    result = run_investigation(
        "Investigate application errors.",
        graph=graph
    )

    print("\nITERATION LIMIT TEST")

    print("Iterations:", result["iteration_count"])

    print("Stop reason:", result["stop_reason"])

    assert (
        result["iteration_count"]
        == settings.MAX_AGENT_ITERATIONS
    )


def test_tool_call_limit():

    calls = [

        {
            "name": "search_logs",
            "args": {
                "service": f"service-{index}",
                "limit": 1
            },
            "id": f"call_{index}",
            "type": "tool_call"
        }

        for index in range(
            settings.MAX_AGENT_TOOL_CALLS + 2
        )
    ]

    mock_model = MockAgentModel([
        AIMessage(
            content="",
            tool_calls=calls
        )
    ])

    graph = build_investigation_graph(
        model=mock_model,
        generate_report = False
    )

    result = run_investigation(
        "Investigate multiple services.",
        graph=graph
    )

    print("\nTOOL CALL LIMIT TEST")

    print("Executed:", result["tool_call_count"])

    assert (
        result["tool_call_count"]
        == settings.MAX_AGENT_TOOL_CALLS
    )

    rejected = [
        item
        for item in result["tool_history"]
        if item["status"] == "rejected"
    ]

    assert len(rejected) == 2


if __name__ == "__main__":

    test_normal_investigation()
    build_investigation_graph
    test_duplicate_calls()

    test_iteration_limit()

    test_tool_call_limit()

    print("\nAll mock agent tests passed.")
