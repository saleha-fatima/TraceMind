
from app.config import settings
from app.retrieval.hybrid import hybrid_retrieval
from app.schemas.retrieval import RetrievalFilters
from app.workflows.state import TraceMindState


def merge_evidence(
    previous_chunks,
    new_chunks,
    relevant_chunk_ids
):

    relevant_ids = set(relevant_chunk_ids)

    # Preserve previously identified useful evidence
    previous_relevant = [
        chunk
        for chunk in previous_chunks
        if chunk["chunk_id"] in relevant_ids
    ]

    merged = {}

    for chunk in previous_relevant + new_chunks:

        chunk_id = chunk["chunk_id"]

        if chunk_id not in merged:
            merged[chunk_id] = chunk

    return list(merged.values())[
        :settings.MAX_CONTEXT_CHUNKS
    ]


def retrieve_evidence(state: TraceMindState):

    query = state.get(
        "retrieval_query",
        state["query"]
    )

    retry_count = state.get("retry_count", 0)

    top_k = min(
        settings.FINAL_TOP_K
        + retry_count
        * settings.CORRECTIVE_TOP_K_INCREMENT,

        settings.MAX_CONTEXT_CHUNKS
    )

    filter_data = state.get("filters") or {}

    filters = (
        RetrievalFilters(**filter_data)
        if filter_data else None
    )

    response = hybrid_retrieval(
        query=query,
        top_k=top_k,
        filters=filters,
        use_reranking=settings.USE_RERANKING
    )

    merged_chunks = merge_evidence(

        previous_chunks=state.get(
            "retrieved_chunks", []
        ),

        new_chunks=response["results"],

        relevant_chunk_ids=state.get(
            "relevant_chunk_ids", []
        )
    )

    history_entry = {
        "attempt": retry_count + 1,
        "query": query,
        "top_k": top_k,
        "retrieved_count": len(response["results"]),
        "merged_count": len(merged_chunks),
        "statistics": response["statistics"]
    }

    return {

        "retrieved_chunks": merged_chunks,

        "retrieval_statistics": response["statistics"],

        "query_history": [
            *state.get("query_history", []),
            query
        ],

        "retrieval_history": [
            *state.get("retrieval_history", []),
            history_entry
        ]
    }
