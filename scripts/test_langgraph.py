
from typing import TypedDict

from langgraph.graph import StateGraph, START, END


# 1. Define shared state
# It defines the structure of our shared state so that every node knows what information is available. It provides type hints, not runtime validation.
class GraphState(TypedDict):

    query: str
    route: str
    response: str


# 2. Define nodes

def classify_query(state: GraphState):
    # for testing purposes its keywrod based, otherwse it will be LLMs intent based
    query = state["query"].lower()

    if any(word in query for word in [
        "crash",
        "failed",
        "timeout",
        "error"
    ]):
        route = "investigation"

    else:
        route = "technical_qa"

    return {"route": route}


def technical_qa(state: GraphState):

    return {
        "response": "Executing technical Q&A workflow."
    }


def investigate_incident(state: GraphState):

    return {
        "response": "Executing incident investigation workflow."
    }


# 3. Define routing logic

def select_route(state: GraphState):

    return state["route"]


# 4. Build the graph

builder = StateGraph(GraphState)

builder.add_node("classify", classify_query)

builder.add_node("technical_qa", technical_qa)

builder.add_node("investigation", investigate_incident)


# 5. Define edges

builder.add_edge(START, "classify")

builder.add_conditional_edges(
    "classify",
    select_route,
    {
        "technical_qa": "technical_qa",
        "investigation": "investigation"
    }
)

builder.add_edge("technical_qa", END)

builder.add_edge("investigation", END)


# 6. Compile the graph
# compile() validates the graph's structure and converts it into an executable workflow.
graph = builder.compile()


# 7. Execute the graph

queries = [
    "How does FastAPI handle asynchronous requests?",
    "My inference API crashes under concurrent requests"
]

for query in queries:

    result = graph.invoke({
        "query": query
    })

    print("\nQuery:", query)
    print("Route:", result["route"])
    print("Response:", result["response"])
