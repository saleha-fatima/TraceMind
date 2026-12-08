#maintaining shared state of langgraph here
from typing import TypedDict, Literal, Any

# total=False means not every field needs to exist when the graph starts.
class TraceMindState(TypedDict, total=False):

    # User input
    query: str

    # Adaptive routing
    route: Literal[
        "technical_qa",
        "investigation",
        "out_of_scope"
    ]

    routing_reason: str

    # Retrieval
    retrieval_query: str
    filters: dict
    retrieved_chunks: list[dict[str, Any]]
    retrieval_statistics: dict

    # Corrective RAG
    evidence_status: Literal[
        "sufficient",
        "partial",
        "insufficient"
    ]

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