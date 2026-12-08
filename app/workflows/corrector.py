
from functools import lru_cache

from app.config import settings
from app.llm.client import get_llm
from app.prompts.correction import CORRECTION_PROMPT
from app.schemas.correction import QueryRewrite
from app.workflows.state import TraceMindState


@lru_cache(maxsize=1)
def get_correction_chain():

    structured_llm = get_llm().with_structured_output(
        QueryRewrite
    )

    return CORRECTION_PROMPT | structured_llm


def rewrite_query(state: TraceMindState):

    current_query = state.get(
        "retrieval_query",
        state["query"]
    )

    chain = get_correction_chain()

    rewrite = chain.invoke({

        "query": state["query"],

        "retrieval_query": current_query,

        "evidence_reason": state.get(
            "evidence_reason", ""
        ),

        "missing_information": "\n".join(
            state.get("missing_information", [])
        ),

        "query_history": "\n".join(
            state.get("query_history", [])
        )
    })

    rewritten_query = (
        rewrite.rewritten_query.strip()
        or current_query
    )

    return {
        "retrieval_query": rewritten_query,

        "rewrite_reason": rewrite.reason,

        "retry_count": (
            state.get("retry_count", 0) + 1
        )
    }


def decide_after_evaluation(state: TraceMindState):

    if state["evidence_status"] == "sufficient":
        return "generate"

    if (
        state.get("retry_count", 0)
        < settings.MAX_RETRIEVAL_RETRIES
    ):
        return "rewrite"

    return "generate"
