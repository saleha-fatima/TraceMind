#maintaining shared state of langgraph here
from typing import Any, Literal, TypedDict


# total=False means not every field needs to exist when the graph starts.
class TraceMindState(TypedDict, total=False):
    # User input
    query: str
    # Adaptive routing
    route: Literal["technical_qa", "investigation", "out_of_scope"]
    routing_reason: str
    # Retrieval
    retrieval_query: str
    filters: dict
    retrieved_chunks: list[dict[str, Any]]
    retrieval_statistics: dict
    # Corrective RAG
    evidence_status: Literal["sufficient", "partial", "insufficient"]
    evidence_reason: str
    retry_count: int
    # Final response
    answer: str
    citations: list[dict]
    relevant_chunk_ids: list[str]
    missing_information: list[str]
    query_history: list[str]
    retrieval_history: list[dict]
    rewrite_reason: str
    investigation_report: dict[str, Any]
    investigation_statistics: dict[str, Any]
    investigation_stop_reason: str
    investigation_evidence_registry: dict[str, Any]
    investigation_evidence: dict[str, Any]
    investigation_tool_history: list[dict[str, Any]]
    output_validation: dict[str, Any]