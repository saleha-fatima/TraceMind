from langchain_core.tools import tool

from app.config import settings
from app.retrieval.hybrid import hybrid_retrieval
from app.schemas.retrieval import RetrievalFilters
from app.schemas.tool_inputs import RetrievalToolInput


def prepare_tool_results(results):
    formatted = []
    for chunk in results:
        metadata = chunk.get("metadata") or {}
        formatted.append({
            "chunk_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "title": chunk["title"],
            "source": chunk["source"],
            "source_type": chunk["source_type"],
            "url": chunk.get("url"),
            "content": chunk["content"],
            "synthetic": metadata.get("synthetic", False)
        })
    return formatted


def retrieve_by_source_type(query, source_type, source=None, top_k=5):
    filters = RetrievalFilters(source=source, source_type=source_type)
    response = hybrid_retrieval(query=query, filters=filters, top_k=top_k, use_reranking=settings.USE_RERANKING)
    chunks = prepare_tool_results(response["results"])
    return {"source_type": source_type, "count": len(chunks), "chunks": chunks}


@tool(args_schema=RetrievalToolInput)
def search_historical_incidents(query: str, source: str | None = None, top_k: int = 5) -> dict:
    """
    Search previously resolved historical incidents
    for similar symptoms, error codes, root causes
    and resolutions.

    Historical incidents are synthetic examples.
    They can suggest possible causes but cannot
    confirm the cause of a current incident.
    """
    return retrieve_by_source_type(query=query, source_type="historical_incident", source=source, top_k=top_k)


@tool(args_schema=RetrievalToolInput)
def search_technical_docs(query: str, source: str | None = None, top_k: int = 5) -> dict:
    """
    Search official technical documentation for
    explanations, troubleshooting guidance,
    configuration details and recommended solutions.

    Use this tool to verify technical hypotheses
    and support recommended actions.
    """
    return retrieve_by_source_type(query=query, source_type="technical_documentation", source=source, top_k=top_k)
