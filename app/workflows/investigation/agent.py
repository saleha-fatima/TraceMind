from functools import lru_cache

from langchain_core.messages import SystemMessage

from app.config import settings
from app.llm.client import get_llm
from app.prompts.investigation import INVESTIGATION_SYSTEM_PROMPT
from app.tools.registry import INVESTIGATION_TOOLS
from app.workflows.investigation.state import InvestigationState


@lru_cache(maxsize=1)
def get_agent_llm():
    return get_llm().bind_tools(INVESTIGATION_TOOLS)


def agent_node(state: InvestigationState, model=None):
    if model is None:
        model = get_agent_llm()
    remaining_calls = max(0, settings.MAX_AGENT_TOOL_CALLS - state.get("tool_call_count", 0))
    system_prompt = (INVESTIGATION_SYSTEM_PROMPT + f"\nRemaining tool calls: {remaining_calls}")
    messages = [SystemMessage(content=system_prompt), *state.get("messages", [])]
    response = model.invoke(messages)
    return {"messages": [response]}


def decide_after_agent(state: InvestigationState):
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", []):
        return "tools"
    return "finish"


def decide_after_tools(state: InvestigationState):
    if (state.get("iteration_count", 0) >= settings.MAX_AGENT_ITERATIONS):
        return "finish"
    if (state.get("tool_call_count", 0) >= settings.MAX_AGENT_TOOL_CALLS):
        return "finish"
    return "agent"
