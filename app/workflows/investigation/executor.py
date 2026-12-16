import json

from langchain_core.messages import ToolMessage
from langgraph.prebuilt import ToolNode

from app.config import settings
from app.tools.registry import INVESTIGATION_TOOLS, TOOL_REGISTRY
from app.workflows.investigation.state import InvestigationState

tool_node = ToolNode(INVESTIGATION_TOOLS, handle_tool_errors=True)


def get_result_count(content):
    if isinstance(content, str):
        try:
            content = json.loads(content)
        except json.JSONDecodeError:
            return None
    if isinstance(content, list):
        content = next((item for item in content if isinstance(item, dict) and "count" in item), None)
    if isinstance(content, dict):
        return content.get("count")
    return None


def get_call_signature(tool_call):
    return json.dumps({"name": tool_call["name"], "args": tool_call["args"]}, sort_keys=True, default=str)


def execute_tools(state: InvestigationState):
    last_message = state["messages"][-1]
    requested_calls = last_message.tool_calls
    signatures = set(state.get("executed_signatures", []))
    history = list(state.get("tool_history", []))
    tool_call_count = state.get("tool_call_count", 0)
    iteration_count = state.get("iteration_count", 0)
    responses = []
    for call in requested_calls:
        name = call["name"]
        signature = get_call_signature(call)
        rejection_reason = None
        if name not in TOOL_REGISTRY:
            rejection_reason = "Unknown tool."
        elif (iteration_count >= settings.MAX_AGENT_ITERATIONS):
            rejection_reason = ("Maximum investigation rounds reached.")
        elif (tool_call_count >= settings.MAX_AGENT_TOOL_CALLS):
            rejection_reason = ("Maximum tool calls reached.")
        elif signature in signatures:
            rejection_reason = ("Identical tool call already executed.")
        if rejection_reason:
            responses.append(ToolMessage(content=rejection_reason, tool_call_id=call["id"], name=name, status="error"))
            history.append({"tool": name, "arguments": call["args"], "status": "rejected", "reason": rejection_reason})
            continue
        signatures.add(signature)
        tool_call_count += 1
        try:
            # Execute one approved call using ToolNode
            single_call_message = (last_message.model_copy(update={"tool_calls": [call]}))
            result = tool_node.invoke({"messages": [single_call_message]})
            response = result["messages"][0]
            responses.append(response)
            result_count = get_result_count(response.content)
            history.append({
                "tool": name,
                "arguments": call["args"],
                "status": ("error" if response.status == "error" else "success"),
                "result_count": result_count
            })
        except Exception:
            responses.append(
                ToolMessage(content=("Tool execution failed. "
                                     "Try another search strategy."),
                            tool_call_id=call["id"],
                            name=name,
                            status="error"))
            history.append({"tool": name, "arguments": call["args"], "status": "error"})
    return {
        "messages": responses,
        "tool_history": history,
        "executed_signatures": sorted(signatures),
        "tool_call_count": tool_call_count,
        "iteration_count": iteration_count + 1
    }
