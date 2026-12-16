from functools import lru_cache, partial

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph

from app.config import settings
from app.workflows.investigation.agent import agent_node, decide_after_agent, decide_after_tools
from app.workflows.investigation.correlation import correlate_evidence
from app.workflows.investigation.executor import execute_tools
from app.workflows.investigation.reporter import generate_investigation_report
from app.workflows.investigation.state import InvestigationState
from app.workflows.observability import timed_node

def finish_investigation(state: InvestigationState):
    if (state.get("iteration_count", 0) >= settings.MAX_AGENT_ITERATIONS):
        reason = "Maximum investigation rounds reached."
    elif (state.get("tool_call_count", 0) >= settings.MAX_AGENT_TOOL_CALLS):
        reason = "Maximum tool calls reached."
    else:
        reason = "Agent concluded evidence gathering."
    return {"stop_reason": reason}


def build_investigation_graph(model=None, report_chain=None, generate_report=True):
    builder = StateGraph(InvestigationState)
    builder.add_node("agent", timed_node("investigation.agent", partial(agent_node, model=model)))
    builder.add_node("tools", timed_node("investigation.tools", execute_tools))
    builder.add_node("finish", timed_node("investigation.finish", finish_investigation))
    builder.add_node("correlate", timed_node("investigation.correlate", correlate_evidence))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", decide_after_agent, {"tools": "tools", "finish": "finish"})
    builder.add_conditional_edges("tools", decide_after_tools, {"agent": "agent", "finish": "finish"})
    builder.add_edge("finish", "correlate")
    if generate_report:
        builder.add_node("report", timed_node("investigation.report",partial(generate_investigation_report, chain=report_chain)))
        builder.add_edge("correlate", "report") #Once evidence correlation finishes, execute the report node.
        builder.add_edge("report", END)
    else:
        builder.add_edge("correlate", END)
    return builder.compile()


@lru_cache(maxsize=1)
def get_investigation_graph():
    return build_investigation_graph()


def run_investigation(query, graph=None):
    if not query.strip():
        raise ValueError("Query cannot be empty")
    if graph is None:
        graph = get_investigation_graph()
    initial_state = {
        "query": query,
        "messages": [HumanMessage(content=query)],
        "iteration_count": 0,
        "tool_call_count": 0,
        "tool_history": [],
        "executed_signatures": [],
        "collected_logs": [],
        "collected_chunks": []
    }
    return graph.invoke(initial_state, config={"recursion_limit": (10 + 2 * settings.MAX_AGENT_ITERATIONS)})
