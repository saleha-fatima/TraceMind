
from functools import lru_cache

from app.llm.client import get_llm
from app.prompts.routing import ROUTING_PROMPT
from app.schemas.routing import RoutingDecision
from app.workflows.state import TraceMindState


@lru_cache(maxsize=1)
def get_routing_chain():

    structured_llm = get_llm().with_structured_output(
        RoutingDecision
    )
    # This is LangChain Expression Language (LCEL). It connects two components into a runnable chain.
    #basically it's as if we are passing the structured routing possible decisions to routing prompt
    return ROUTING_PROMPT | structured_llm


def route_query(state: TraceMindState):

    query = state["query"]

    if not query.strip():
        raise ValueError("Query cannot be empty")

    chain = get_routing_chain()

    decision = chain.invoke({
        "query": query
    })

    return {
        "route": decision.route,
        "routing_reason": decision.reason,
        "retrieval_query": query,
        "retry_count": 0
    }


def select_route(state: TraceMindState):

    return state["route"]
