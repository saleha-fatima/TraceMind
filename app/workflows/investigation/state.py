from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class InvestigationState(TypedDict, total=False):
    query: str
    # add_messages tells LangGraph how to merge message updates. New messages are appended, while messages with matching IDs can be updated.
    # we call this concept reducers
    messages: Annotated[list[BaseMessage], add_messages]
    iteration_count: int
    tool_call_count: int
    tool_history: list[dict[str, Any]]
    executed_signatures: list[str]
    collected_logs: list[dict[str, Any]]
    collected_chunks: list[dict[str, Any]]
    stop_reason: str
    report: dict[str, Any]
    correlated_evidence: dict[str, Any]
    investigation_report: dict[str, Any]
    investigation_statistics: dict[str, Any]
    investigation_stop_reason: str
