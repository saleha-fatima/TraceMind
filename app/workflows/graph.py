
from functools import lru_cache

from langgraph.graph import StateGraph, START, END

from app.config import settings
from app.workflows.state import TraceMindState

from app.workflows.router import (
    route_query,
    select_route
)

from app.workflows.retriever import retrieve_evidence

from app.workflows.evaluator import evaluate_evidence

from app.workflows.corrector import (
    rewrite_query,
    decide_after_evaluation
)

from app.workflows.generator import (
    generate_answer,
    handle_out_of_scope
)


@lru_cache(maxsize=1)
def build_workflow():

    builder = StateGraph(TraceMindState)

    # Register all nodes

    builder.add_node("router", route_query)

    builder.add_node("retrieve", retrieve_evidence)

    builder.add_node("evaluate", evaluate_evidence)

    builder.add_node("rewrite", rewrite_query)

    builder.add_node("generate", generate_answer)

    builder.add_node("out_of_scope",handle_out_of_scope)

    # Entry point

    builder.add_edge(START, "router")

    # Adaptive routing

    builder.add_conditional_edges(
        "router",
        select_route,
        {
            "technical_qa": "retrieve",
            "investigation": "retrieve", #for now investigation also passes through hybrid retrieval, next we will add the agentic workflow against it
            "out_of_scope": "out_of_scope"
        }
    )

    # Evaluate retrieved evidence

    builder.add_edge("retrieve", "evaluate")

    # Corrective routing

    builder.add_conditional_edges(
        "evaluate",
        decide_after_evaluation,
        {
            "generate": "generate",
            "rewrite": "rewrite"
        }
    )

    # Corrective retrieval loop

    builder.add_edge("rewrite", "retrieve")

    # Exit points

    builder.add_edge("generate", END)

    builder.add_edge("out_of_scope", END)

    return builder.compile()


def run_workflow(query, filters=None):

    if not query.strip():
        raise ValueError("Query cannot be empty")

    graph = build_workflow()

    initial_state = {
        "query": query,
        "filters": filters or {},
        "retry_count": 0,
        "query_history": [],
        "retrieval_history": [],
        "retrieved_chunks": [],
        "relevant_chunk_ids": [],
        "missing_information": [],
        "citations": []
    }
    # MAX_RETRIEVAL_RETRIES:Business logic controlling corrective retrieval attempts
    # recursion_limit:LangGraph safety mechanism limiting graph execution steps
    result = graph.invoke(
        initial_state,
        config={
            "recursion_limit": (
                10 + 3 * settings.MAX_RETRIEVAL_RETRIES
            )
        }
    )

    return result
