
from functools import lru_cache

from app.llm.client import get_llm
from app.prompts.evidence import EVIDENCE_PROMPT
from app.schemas.evidence import EvidenceEvaluation
from app.retrieval.context import format_context
from app.workflows.state import TraceMindState


@lru_cache(maxsize=1)
def get_evaluation_chain():

    structured_llm = get_llm().with_structured_output(
        EvidenceEvaluation
    )

    return EVIDENCE_PROMPT | structured_llm


def evaluate_evidence(state: TraceMindState):

    chunks = state.get("retrieved_chunks", [])

    # Avoid unnecessary LLM calls
    if not chunks:

        return {
            "evidence_status": "insufficient",
            "evidence_reason": "No chunks were retrieved.",
            "relevant_chunk_ids": [],
            "missing_information": [
                state["query"]
            ]
        }

    context = format_context(chunks)

    chain = get_evaluation_chain()

    evaluation = chain.invoke({
        "query": state["query"],
        "context": context
    })

    # Validate returned chunk IDs
    valid_ids = {
        chunk["chunk_id"]
        for chunk in chunks
    }

    relevant_ids = list(dict.fromkeys(
        chunk_id
        for chunk_id in evaluation.relevant_chunk_ids
        if chunk_id in valid_ids
    ))

    status = evaluation.status
    reason = evaluation.reason

    if not relevant_ids:

        status = "insufficient"

        reason = (
            "No valid supporting chunk IDs "
            "were identified."
        )

    return {
        "evidence_status": status,
        "evidence_reason": reason,
        "relevant_chunk_ids": relevant_ids,
        "missing_information": (
            evaluation.missing_information
        )
    }
