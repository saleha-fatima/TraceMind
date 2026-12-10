from functools import lru_cache, partial

from langgraph.graph import END, START, StateGraph

from app.config import settings
from app.workflows.corrector import decide_after_evaluation, rewrite_query
from app.workflows.evaluator import evaluate_evidence
from app.workflows.generator import generate_answer, handle_out_of_scope
from app.workflows.investigation_adapter import investigation_node
from app.workflows.retriever import retrieve_evidence
from app.workflows.router import route_query, select_route
from app.workflows.state import TraceMindState


def create_workflow(router_node=None, investigation_graph=None):
    builder = StateGraph(TraceMindState)
    # Register existing Day 4 nodes
    builder.add_node("router", router_node or route_query)
    builder.add_node("retrieve", retrieve_evidence)
    builder.add_node("evaluate", evaluate_evidence)
    builder.add_node("rewrite", rewrite_query)
    builder.add_node("generate", generate_answer)
    builder.add_node("out_of_scope", handle_out_of_scope)
    # Register Day 5 investigation adapter
    builder.add_node("investigation", partial(investigation_node, investigation_graph=investigation_graph))
    builder.add_edge(START, "router")
    # Adaptive routing
    builder.add_conditional_edges("router", select_route, {
        "technical_qa": "retrieve",
        "investigation": "investigation",
        "out_of_scope": "out_of_scope"
    })
    # Corrective RAG workflow
    builder.add_edge("retrieve", "evaluate")
    builder.add_conditional_edges("evaluate", decide_after_evaluation, {"generate": "generate", "rewrite": "rewrite"})
    builder.add_edge("rewrite", "retrieve")
    # Terminal nodes
    builder.add_edge("generate", END)
    builder.add_edge("investigation", END)
    builder.add_edge("out_of_scope", END)
    return builder.compile()


@lru_cache(maxsize=1)
def build_workflow():
    return create_workflow()


def run_workflow(query, filters=None, graph=None):
    if not query.strip():
        raise ValueError("Query cannot be empty")
    if graph is None:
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
    return graph.invoke(initial_state, config={"recursion_limit": (10 + 3 * settings.MAX_RETRIEVAL_RETRIES)})
